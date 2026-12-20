"""G5 combined gate (AMA-144): when should the assistant refuse because its context holds no answer?

    leave_relevant_out  drop every section graded >= 1 from a scored run, so the next top k holds no answer
    write               that run as `<system>-lro` in an experiment folder, next to a link to the source run, so
                        `gate` and `generate` read both from one folder and write their answers under it
    collect             the refusal decisions of the answer and judge runs, from an explicit list of answer files,
                        into `decisions.<split>.json` (query ids only, no KB text): the committed input of `compare`
    compare             the gates (score threshold, the LLM's own [NO_ANSWER], the sufficient-context judge and their
                        combinations) on the real lists and on real + leave-relevant-out: refusals with Wilson
                        intervals, the score's AUROC, judge calls and cost, exact McNemar over queries

The labels come from the retrieval qrels (sufficient = a grade-2 section in the top k), never from the answers.
"""
from __future__ import annotations

import json
import math
import os
import statistics
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path

import numpy as np

from . import benchmark
from .analysis import auroc, read_scored_run, run_of
from .common import sha256_file
from .evaluate import RESULTS, git_info, holm, read_qrels, write_run
from .models import CACHE

Run = dict[str, list[tuple[str, float]]]
Qrels = dict[str, dict[str, int]]

SYSTEM, SIGNAL = "k6-llm-rerank/k6-haiku-n20", "g5-score-signal/g5-minilm-stage"  # the context, and its score
MODEL = "claude-haiku-5-5"
PRICE = (0.10, 0.50)  # USD per million tokens in / out, Claude Haiku 5.5
SETTINGS = {"llm": "vi-k5-low-nothink", "judge-off": "judge-k5-low-nothink", "judge-adaptive": "judge-k5-low"}
JUDGES = {"judge-off": "thinking off", "judge-adaptive": "adaptive thinking"}
REPEAT = "r2"  # a second, live run of a setting on the same contexts: how often does a decision change?
# every answer run of the card, per query variant: `collect` reads these files and nothing else
RUNS = {None: ("llm", "judge-off", "judge-adaptive", "llm-r2", "judge-adaptive-r2"),
        "nodiac": ("llm", "judge-off", "judge-adaptive")}


def leave_relevant_out(run: Run, qrels: Qrels, judged_only: bool = False) -> Run:
    """Order and scores are kept, so the top score of a list is the signal among the remaining candidates. An
    unjudged section stays (it may hold an answer: count them with `unjudged_in_top`) unless `judged_only`, which
    keeps only the sections judged grade 0."""
    missing = -1 if judged_only else 0
    return {q: [(s, v) for s, v in hits if qrels.get(q, {}).get(s, missing) == 0] for q, hits in run.items()}


def unjudged_in_top(run: Run, qrels: Qrels, k: int = 5) -> int:
    return sum(s not in qrels.get(q, {}) for q, hits in run.items() for s, _ in hits[:k])


def refuse(score: float, threshold: float, judge: Callable[[], bool] | None = None, mode: str = "score",
           band: float = 0.0, llm: bool = False) -> bool:
    """True = refuse to answer. `llm`: the answer started with [NO_ANSWER]. `judge()` is True when the judge finds
    the context insufficient; it is only called when the mode needs it (never for "score" and "llm", for "or" only
    above the threshold, for "and" only below it, for "band" only within `band` of the threshold, for
    "llm-or-judge" only when the LLM answered), so the caller can count the extra calls."""
    low = score < threshold
    if mode == "score":
        return low
    if mode == "llm":
        return llm
    if mode == "judge":
        return judge()
    if mode == "or":
        return low or judge()
    if mode == "and":
        return low and judge()
    if mode == "band":
        return judge() if abs(score - threshold) <= band else low
    if mode == "llm-or-judge":
        return llm or judge()
    raise ValueError(f"unknown gate mode: {mode}")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return (float("nan"), float("nan"))
    p, d = k / n, 1 + z * z / n
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return ((p + z * z / (2 * n)) / d - half, (p + z * z / (2 * n)) / d + half)


def threshold(scores: list[float], sufficient: list[bool], cap: float | None = None) -> float:
    """The cut with the best (insufficient refused) - (sufficient refused), Youden's J; ties: the lowest cut.
    With `cap`: the highest cut that refuses at most that share of the sufficient ones."""
    cuts = sorted(set(scores))
    cuts = [cuts[0] - 1] + [(a + b) / 2 for a, b in pairwise(cuts)]
    bad, good = max(1, sufficient.count(False)), max(1, sufficient.count(True))
    j = lambda t: (sum(s < t and not ok for s, ok in zip(scores, sufficient)) / bad
                   - sum(s < t and ok for s, ok in zip(scores, sufficient)) / good)
    if cap is not None:
        return max(t for t in cuts if sum(s < t and ok for s, ok in zip(scores, sufficient)) / good <= cap)
    return max(cuts, key=lambda t: (j(t), -t))


def mcnemar(a: list[bool], b: list[bool], groups: list[str]) -> tuple[int, int, float]:
    """Exact McNemar over groups (queries): a query counts for the gate that refuses more of its instances.
    Returns (queries where a refuses more, where b refuses more, two-sided exact binomial p)."""
    diff: dict[str, int] = {}
    for x, y, g in zip(a, b, groups):
        diff[g] = diff.get(g, 0) + x - y
    more, less = sum(d > 0 for d in diff.values()), sum(d < 0 for d in diff.values())
    n = more + less
    return more, less, min(1.0, 2 * sum(math.comb(n, i) for i in range(min(more, less) + 1)) / 2 ** n)


def write(experiment: str, source: str, split: str = "dev", variant: str | None = None, repeat: str | None = None,
          judged_only: bool = True, k: int = 5, results: Path = RESULTS, root: Path = benchmark.BENCH) -> list[str]:
    """For `source` ("experiment/system"), in `experiment`: `<system>`, a link to the source run, and `<system>-lro`,
    its leave-relevant-out run, each with the record `analysis.run_of` reads. With `repeat`, the same two under
    `<system>-<repeat>` and `<system>-lro-<repeat>`, so a second answer run gets its own files. `git` is the state
    of this code; the source run's own state is kept in `source_git`."""
    (src_exp, system), suffix = source.split("/"), f".{variant}" if variant else ""
    src = json.loads((results / src_exp / f"{system}{suffix}.{split}.json").read_text(encoding="utf-8"))
    qrels_path = root / "qrels" / f"{split}.qrels"
    qrels, folder = read_qrels(qrels_path), results / experiment
    run = read_scored_run(results / src_exp / src["run_file"])
    kept = leave_relevant_out(run, qrels, judged_only)
    lro_file = f"runs/{split}/{system}-lro{suffix}.run"
    write_run(folder / lro_file, f"{system}-lro{suffix}", kept)
    rank = {q: {s: r for r, (s, _) in enumerate(hits, 1)} for q, hits in run.items()}
    depth = [rank[q][hits[k - 1][0]] for q, hits in kept.items() if len(hits) >= k]  # source rank of the k-th kept
    base = {"split": split, "variant": variant, "experiment": experiment, "source": source,
            "source_git": src.get("git"), "index": src.get("index"), "qrels_sha256": sha256_file(qrels_path),
            "git": git_info(), "queries": len(run)}
    link = {**base, "run_file": Path(os.path.relpath(results / src_exp / src["run_file"], folder)).as_posix()}
    lro = {**base, "run_file": lro_file, "judged_only": judged_only, "k": k,
           "shortest_list": min(map(len, kept.values())), "unjudged_in_top_k": unjudged_in_top(kept, qrels, k),
           "unjudged_in_top_k_without_judged_only": unjudged_in_top(leave_relevant_out(run, qrels), qrels, k),
           "top_section_unchanged": sum(kept[q][:1] == run[q][:1] for q in run),
           "top_k_unchanged": sum([s for s, _ in kept[q][:k]] == [s for s, _ in run[q][:k]] for q in run),
           "source_rank_of_kth": {"median": statistics.median(depth), "max": max(depth)}}
    tags = []
    for extra in ("", f"-{repeat}") if repeat else ("",):
        for name, record in ((f"{system}{extra}", link), (f"{system}-lro{extra}", lro)):
            tags.append(name + suffix)
            (folder / f"{name}{suffix}.{split}.json").write_text(
                json.dumps({"tag": name + suffix, "system": name, **record}, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8")
    print(f"{experiment}: {', '.join(tags)}; leave-relevant-out: shortest list {lro['shortest_list']}, "
          f"unjudged in the top {k}: {lro['unjudged_in_top_k']} (without judged_only: "
          f"{lro['unjudged_in_top_k_without_judged_only']}) of {k * len(run)}")
    return tags


def answer_files(experiment: str, split: str = "dev", answers: Path = CACHE / "answers") -> dict[tuple[str, str], Path]:
    """(run tag, decision name) -> answer file, for every run in RUNS on the real and the leave-relevant-out list."""
    name, files = SYSTEM.split("/")[1], {}
    for variant, gates in RUNS.items():
        suffix = f".{variant}" if variant else ""
        for kind in ("", "-lro"):
            for gate in gates:
                first = gate.removesuffix(f"-{REPEAT}")
                extra = f"-{REPEAT}" if gate != first else ""
                files[f"{name}{kind}{suffix}", gate] = (
                    answers / experiment / f"{name}{kind}{extra}{suffix}.{MODEL}.{SETTINGS[first]}.{split}.jsonl")
    return files


def collect(experiment: str = "g5-combined-gate", split: str = "dev", results: Path = RESULTS,
            root: Path = benchmark.BENCH, answers: Path = CACHE / "answers") -> Path:
    """{run tag: {decision name: [query ids refused]}} from `answer_files`. A missing or incomplete file stops it:
    the list is explicit, so a run that was not made cannot be silently left out or replaced by another file."""
    out: dict[str, dict[str, list[str]]] = {}
    for (tag, gate), path in answer_files(experiment, split, answers).items():
        if not path.is_file():
            raise SystemExit(f"{path} is missing: run `pipeline generate --experiment {experiment}` for it first")
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        variant = tag.split(".", 1)[1] if "." in tag else None
        wanted = {q["query_id"] for q in benchmark.queries(split, root, variant)}
        if {r["query_id"] for r in rows} != wanted:
            raise SystemExit(f"{path}: {len(rows)} answers, expected the {len(wanted)} queries of {tag}")
        out.setdefault(tag, {})[gate] = sorted(r["query_id"] for r in rows if r["abstained"])
    path = results / experiment / f"decisions.{split}.json"
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"{path}: " + "; ".join(f"{tag} {gate} {len(ids)}" for tag, gates in out.items() for gate, ids in gates.items()))
    return path


def gate_rows(cap: float, rerun: bool) -> list[tuple[str, str, str | None, float | None, bool]]:
    """(label, mode of `refuse`, judge setting, cap of the threshold, on the second run) for every gate compared."""
    combined = (("c", "judge", "judge"), ("d", "or", "score OR judge"), ("e", "and", "score AND judge"),
                ("f", "band", "score, judge in the band"), ("g", "llm-or-judge", "LLM OR judge"))
    rows = [("(a) score", "score", None, None, False), ("(b) LLM `[NO_ANSWER]`", "llm", None, None, False)]
    rows += [(f"({letter}) {text}, {JUDGES[j]}", mode, j, None, False) for letter, mode, text in combined for j in JUDGES]
    rows += [(f"(a) score, capped at {cap:.0%}", "score", None, cap, False)]
    rows += [(f"({letter}) {text}, {JUDGES[j]}, capped at {cap:.0%}", mode, j, cap, False)
             for letter, mode, text in (combined[1], combined[3]) for j in JUDGES]
    if rerun:
        rows += [("(b) LLM `[NO_ANSWER]`, second run", "llm", None, None, True),
                 ("(c) judge, adaptive thinking, second run", "judge", "judge-adaptive", None, True),
                 ("(g) LLM OR judge, adaptive thinking, second run", "llm-or-judge", "judge-adaptive", None, True)]
    return rows


def compare(experiment: str = "g5-combined-gate", split: str = "dev", variant: str | None = None, k: int = 5,
            cap: float = 0.05, n: int = 1000, seed: int = 0, results: Path = RESULTS,
            root: Path = benchmark.BENCH) -> Path:
    """Reads only committed files: the runs, the qrels, `decisions.<split>.json` and the generate records (tokens).
    Thresholds: leave one query out (its real and its synthetic instance together); band = half the training
    scores' standard deviation (a fixed rule, not tuned); capped rows: the highest cut that refuses at most `cap` of
    the sufficient training queries. AUROC interval: bootstrap over queries."""
    folder, suffix = results / experiment, f".{variant}" if variant else ""
    qrels = read_qrels(root / "qrels" / f"{split}.qrels")
    decisions = json.loads((folder / f"decisions.{split}.json").read_text(encoding="utf-8"))
    name, signal = SYSTEM.split("/")[1], SIGNAL.split("/")[1]
    items, records, real, same = [], {}, {}, 0
    for kind in ("", "-lro"):
        tag = f"{name}{kind}{suffix}"
        run, score = run_of(folder, tag, split), run_of(folder, f"{signal}{kind}{suffix}", split)
        for gate, setting in SETTINGS.items():
            records[bool(kind), gate] = json.loads(
                (folder / f"{tag}.{MODEL}.{setting}.gen.{split}.json").read_text(encoding="utf-8"))
        for q, hits in run.items():
            context = [s for s, _ in hits[:k]]
            if not kind:
                real[q] = context
            elif context == real[q]:  # nothing graded >= 1 in the real top k: the same instance, counted once
                same += 1
                continue
            grades = [qrels.get(q, {}).get(s) for s in context]  # None = not judged
            items.append({"q": q, "lro": bool(kind), "score": score[q][0][1], "ok": 2 in grades, "grades": grades,
                          **{gate: q in ids for gate, ids in decisions[tag].items()}})
    rerun = f"llm-{REPEAT}" in items[0]
    second = {gate: f"{gate}-{REPEAT}" for gate in ("llm", "judge-adaptive")}

    def per_call(gate: str, kinds: set[bool]) -> tuple[float, float, float]:
        """Prompt tokens, output tokens and USD of one call of a setting, over the records of the set."""
        used = [records[kind, gate] for kind in sorted(kinds)]
        calls = sum(r["queries"] for r in used)
        tin, tout = (sum(r["tokens"][key] for r in used) / calls for key in ("prompt_tokens", "completion_tokens"))
        return tin, tout, (tin * PRICE[0] + tout * PRICE[1]) / 1e6

    title = f"{split}{', ' + variant if variant else ''}"
    lines = [f"# {experiment}: refusal gates on {title} (context: top {k} of `{name}`, score: top of `{signal}`)", "",
             (f"Answers `{SETTINGS['llm']}`, judge `{SETTINGS['judge-off']}` (thinking off) and "
              f"`{SETTINGS['judge-adaptive']}` (adaptive thinking), model `{MODEL}`. Intervals: 95% Wilson over "
              "instances. Thresholds: leave one query out. Latency is not official (shared laptop, runs in parallel)."),
             ""]
    lines += ["| Call | Prompt tokens | Output tokens | USD per call | p50 ms | p95 ms |", "|---|---|---|---|---|---|"]
    for gate in SETTINGS:
        tin, tout, usd = per_call(gate, {False, True})
        lat = [records[kind, gate]["latency_ms"] for kind in (False, True)]
        lines.append(f"| {gate} | {tin:.0f} | {tout:.0f} | {usd:.5f} | {'/'.join(str(x['p50']) for x in lat)} | "
                     f"{'/'.join(str(x['p95']) for x in lat)} |")
    lines += ["", (f"p50 and p95: real list / leave-relevant-out list. Leave-relevant-out lists with the real top {k} "
                   f"(it holds no section graded 1 or 2), counted once, as real: {same}."), ""]
    rng = np.random.default_rng(seed)
    for what, rows in ((f"Real {title}", [i for i in items if not i["lro"]]),
                       (f"Real {title} + leave-relevant-out", items)):
        bad = [i for i in rows if not i["ok"]]
        good = len(rows) - len(bad)
        sc, lab = np.array([i["score"] for i in rows]), np.array([i["ok"] for i in rows])
        qids = sorted({i["q"] for i in rows})
        of = {q: [j for j, i in enumerate(rows) if i["q"] == q] for q in qids}
        boots = []
        for _ in range(n):  # resample queries with their real and synthetic instances
            idx = [j for q in rng.choice(qids, size=len(qids)) for j in of[q]]
            boots.append(auroc(sc[idx], lab[idx]))
        lo, hi = np.nanquantile(boots, [0.025, 0.975])
        cut = {}  # held-out query -> ({cap: threshold}, band), from the other queries
        for q in qids:
            train = [x for x in rows if x["q"] != q]
            scores, oks = [x["score"] for x in train], [x["ok"] for x in train]
            cut[q] = ({c: threshold(scores, oks, c) for c in (None, cap)}, statistics.pstdev(scores) / 2)
        lines += [(f"## {what}: {len(rows)} instances of {len(qids)} queries, {len(bad)} insufficient"
                   f" ({sum(i['lro'] for i in bad)} synthetic); score AUROC {auroc(sc, lab):.3f}, "
                   f"95% CI [{lo:.3f}, {hi:.3f}] (bootstrap over queries)"), "",
                  ("| Gate | Insufficient refused | 95% CI | Sufficient refused | 95% CI | Judge calls per query | "
                   "Extra USD per 1,000 queries |"), "|---|---|---|---|---|---|---|"]
        decided = {}
        for label, mode, judge, limit, again in gate_rows(cap, rerun):
            calls, refused = [], []
            for i in rows:
                llm = i[second["llm"]] if again else i["llm"]
                key = second.get(judge, judge) if again else judge
                ask = lambda i=i, key=key, calls=calls: calls.append(1) or i[key]
                refused.append(refuse(i["score"], cut[i["q"]][0][limit], ask, mode, cut[i["q"]][1], llm))
            decided[label] = refused
            hit = sum(r and not i["ok"] for r, i in zip(refused, rows))
            false = sum(r and i["ok"] for r, i in zip(refused, rows))
            (a, b), (c, d) = wilson(hit, len(bad)), wilson(false, good)
            usd = len(calls) / len(rows) * per_call(judge, {i["lro"] for i in rows})[2] * 1000 if judge else 0
            lines.append(f"| {label} | {hit}/{len(bad)} | [{a:.2f}, {b:.2f}] | {false}/{good} | [{c:.2f}, {d:.2f}] | "
                         f"{len(calls) / len(rows):.2f} | {usd:.2f} |")
        llm, off, adaptive = "(b) LLM `[NO_ANSWER]`", "thinking off", "adaptive thinking"
        pairs = [(f"({letter}) {text}, {j}", llm) for letter, text in (("c", "judge"), ("g", "LLM OR judge"))
                 for j in (off, adaptive)] + [(f"(c) judge, {adaptive}", f"(c) judge, {off}")]
        if rerun:
            pairs += [(label, label + ", second run") for label in (llm, f"(c) judge, {adaptive}",
                                                                   f"(g) LLM OR judge, {adaptive}")]
        lines += ["", ("Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its "
                       "instances); Holm over the tests of this table. \"Changed\" = instances with a different "
                       "decision."), "",
                  "| A against B | Instances | Changed | Queries where A refuses more | Where B refuses more | p | p, Holm |",
                  "|---|---|---|---|---|---|---|"]
        tests = []
        for one, two in pairs:
            for kind, keep in (("insufficient", False), ("sufficient", True)):
                sel = [j for j, i in enumerate(rows) if i["ok"] == keep]
                x, y = [decided[one][j] for j in sel], [decided[two][j] for j in sel]
                tests.append((f"| {one} against {two} | {kind}, {len(sel)} | {sum(a != b for a, b in zip(x, y))}",
                              *mcnemar(x, y, [rows[j]["q"] for j in sel])))
        small = lambda p: f"{p:.4f}" if p >= 0.0001 else "< 0.0001"
        lines += [f"{head} | {more} | {less} | {small(pv)} | {small(adj)} |"
                  for (head, more, less, pv), adj in zip(tests, holm([t[3] for t in tests]))]
        lines.append("")
        if not any(i["lro"] for i in rows):  # the real insufficient queries, one by one
            names = list(decisions[name + suffix])
            lines += [(f"The {len(bad)} insufficient real queries (R = refuses or says insufficient; threshold: the "
                       "held-out cut of (a)):"), "",
                      f"| Query | Grades of the top {k} | Top score | Threshold | {' | '.join(names)} |",
                      "|---|---|---|---|" + "---|" * len(names)]
            lines += [f"| {i['q']} | {' '.join('-' if g is None else str(g) for g in i['grades'])} | {i['score']:.2f} | "
                      f"{cut[i['q']][0][None]:.2f} | {' | '.join('R' if i[g] else '.' for g in names)} |" for i in bad]
            lines.append("")
    path = folder / f"gates-{split}{suffix}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return path
