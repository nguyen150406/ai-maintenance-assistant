"""G5 combined gate (AMA-144): contexts that are insufficient by construction, and the refusal decision.

    leave_relevant_out  drop every section graded >= 1 from a scored run, so the next top k holds no answer; the
                        result has the shape of `analysis.read_scored_run`, so `evaluate.write_run` turns it back
                        into a run file that `gate` and `generate` read
    refuse              one decision for the gates compared: score threshold, judge, OR, AND, judge in a band
"""
from __future__ import annotations

from collections.abc import Callable
from itertools import pairwise

Run = dict[str, list[tuple[str, float]]]
Qrels = dict[str, dict[str, int]]


def leave_relevant_out(run: Run, qrels: Qrels, judged_only: bool = False) -> Run:
    """Order and scores are kept, so the top score of a list is the signal among the remaining candidates. An
    unjudged section stays (it may hold an answer: count them with `unjudged_in_top`) unless `judged_only`, which
    keeps only the sections judged grade 0."""
    missing = -1 if judged_only else 0
    return {q: [(s, v) for s, v in hits if qrels.get(q, {}).get(s, missing) == 0] for q, hits in run.items()}


def unjudged_in_top(run: Run, qrels: Qrels, k: int = 5) -> int:
    return sum(s not in qrels.get(q, {}) for q, hits in run.items() for s, _ in hits[:k])


def refuse(score: float, threshold: float, judge: Callable[[], bool] | None = None, mode: str = "score",
           band: float = 0.0) -> bool:
    """True = refuse to answer. `judge()` is True when the judge finds the context insufficient; it is only called
    when the mode needs it (never for "score", for "or" only above the threshold, for "and" only below it, for
    "band" only within `band` of the threshold), so the caller can count the extra calls."""
    low = score < threshold
    if mode == "score":
        return low
    if mode == "judge":
        return judge()
    if mode == "or":
        return low or judge()
    if mode == "and":
        return low and judge()
    if mode == "band":
        return judge() if abs(score - threshold) <= band else low
    raise ValueError(f"unknown gate mode: {mode}")


def write(experiment: str, source: str, system: str, split: str = "dev", judged_only: bool = True) -> str:
    """Write the leave-relevant-out run of `source` ("experiment/system") as `<system>-lro` in `experiment`, with
    the small record `analysis.run_of` reads, so `gate` and `generate` take it as any other run."""
    import json

    from . import benchmark
    from .analysis import run_of
    from .evaluate import RESULTS, read_qrels, write_run

    qrels = read_qrels(benchmark.BENCH / "qrels" / f"{split}.qrels")
    src = RESULTS / source.split("/")[0]
    kept = leave_relevant_out(run_of(src, system, split), qrels, judged_only)
    tag, folder = f"{system}-lro", RESULTS / experiment
    write_run(folder / "runs" / split / f"{tag}.run", tag, kept)
    record = {"tag": tag, "system": tag, "split": split, "experiment": experiment, "source": f"{source}",
              "judged_only": judged_only, "run_file": f"runs/{split}/{tag}.run", "queries": len(kept),
              "shortest_list": min(map(len, kept.values())), "unjudged_in_top5": unjudged_in_top(kept, qrels)}
    (folder / f"{tag}.{split}.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return tag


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
    import math

    diff: dict[str, int] = {}
    for x, y, g in zip(a, b, groups):
        diff[g] = diff.get(g, 0) + x - y
    more, less = sum(d > 0 for d in diff.values()), sum(d < 0 for d in diff.values())
    n = more + less
    return more, less, min(1.0, 2 * sum(math.comb(n, i) for i in range(min(more, less) + 1)) / 2 ** n)


def compare(experiment: str = "g5-combined-gate", split: str = "dev", k: int = 5,
            setting: str = "claude-haiku-5-5.{}-k5-low-nothink", judge_setting: str | None = None,
            cap: float = 0.05, n: int = 1000, seed: int = 0) -> str:
    """Gates on the real lists (system k6-haiku-n20, signal g5-minilm-stage) and on real + leave-relevant-out.
    Thresholds: leave one query out (its real and its synthetic instance together); band = half the training
    scores' standard deviation (fixed rule, not tuned). `cap` rows: the threshold is the highest cut that refuses at
    most that share of the sufficient training queries. `judge_setting`: the judge's runs when they differ from the
    answer's (e.g. "claude-haiku-5-5.{}-k5-low", adaptive thinking). AUROC CI: bootstrap over queries."""
    import json
    import statistics

    import numpy as np

    from . import benchmark
    from .analysis import auroc, run_of
    from .evaluate import RESULTS, read_qrels
    from .generate import CACHE

    qrels = read_qrels(benchmark.BENCH / "qrels" / f"{split}.qrels")
    said = lambda exp, system, prompt, setting=setting: {r["query_id"]: r["abstained"] for r in map(json.loads, (
        CACHE / "answers" / exp / f"{system}.{setting.format(prompt)}.{split}.jsonl").read_text("utf-8").splitlines())}
    # ponytail: the two judge settings that were run are named here; a parameter when a third one exists
    other_setting = setting if judge_setting else "claude-haiku-5-5.{}-k5-low"
    items = []  # (query, kind, score, sufficient, llm abstained, judge says insufficient, the other judge setting)
    for kind, exp, system, sig_exp, sig in (("real", "k6-llm-rerank", "k6-haiku-n20", "g5-score-signal", "g5-minilm-stage"),
                                            ("lro", experiment, "k6-haiku-n20-lro", experiment, "g5-minilm-stage-lro")):
        run, score = run_of(RESULTS / exp, system, split), run_of(RESULTS / sig_exp, sig, split)
        llm, judge = said(exp, system, "vi"), said(exp, system, "judge", judge_setting or setting)
        other = said(exp, system, "judge", other_setting)
        for q, hits in run.items():
            ok = any(qrels.get(q, {}).get(s) == 2 for s, _ in hits[:k])
            items.append((q, kind, score[q][0][1], ok, llm[q], judge[q], other[q]))
    lines = [f"# {experiment}: gates on {split} (system k6-haiku-n20, signal g5-minilm-stage top score)", "",
             f"Answers: `{setting.format('vi')}`; judge: `{(judge_setting or setting).format('judge')}`.", ""]
    rng = np.random.default_rng(seed)
    for name, rows in (("real dev", [i for i in items if i[1] == "real"]), ("real dev + leave-relevant-out", items)):
        bad = [i for i in rows if not i[3]]
        sc, lab = np.array([i[2] for i in rows]), np.array([i[3] for i in rows])
        qids = sorted({i[0] for i in rows})
        of = {q: [j for j, i in enumerate(rows) if i[0] == q] for q in qids}
        boots = []
        for _ in range(n):  # resample queries with their real and synthetic instances
            idx = [j for q in rng.choice(qids, size=len(qids)) for j in of[q]]
            boots.append(auroc(sc[idx], lab[idx]))
        lo, hi = np.nanquantile(boots, [0.025, 0.975])
        lines += [(f"## {name}: {len(rows)} instances, {len(bad)} insufficient"
                   f"{' (' + str(sum(i[1] == 'lro' for i in bad)) + ' synthetic)' if len(rows) > 50 else ''}; "
                   f"score AUROC {auroc(sc, lab):.3f}, 95% CI [{lo:.3f}, {hi:.3f}] (bootstrap over queries)"), "",
                  "| Gate | Insufficient refused (recall) | 95% Wilson | Sufficient refused | 95% Wilson | Judge calls per query |",
                  "|---|---|---|---|---|---|"]
        gates = [(g, g, None) for g in ("score", "llm", "judge", "or", "and", "band", "llm-or-judge")]
        gates += [(f"{g}, sufficient refused capped at {cap:.0%} in training", g, cap) for g in ("score", "or", "band")]
        decided = {f"judge `{other_setting.format('judge')}`": [i[6] for i in rows]}
        for label, gate, limit in gates:
            refused, calls = [], 0
            decided[label] = refused
            for i in rows:
                train = [t for t in rows if t[0] != i[0]]
                t = threshold([x[2] for x in train], [x[3] for x in train], limit)
                band = statistics.pstdev([x[2] for x in train]) / 2
                called = []
                judge = lambda called=called, i=i: called.append(1) or i[5]
                if gate == "llm":
                    refused.append(i[4])
                elif gate == "llm-or-judge":  # the judge is asked only when the LLM answered
                    refused.append(i[4] or judge())
                else:
                    refused.append(refuse(i[2], t, judge, gate, band))
                calls += len(called)
            hit = sum(r and not i[3] for r, i in zip(refused, rows))
            false = sum(r and i[3] for r, i in zip(refused, rows))
            good = len(rows) - len(bad)
            (a, b), (c, d) = wilson(hit, len(bad)), wilson(false, good)
            lines.append(f"| {label} | {hit}/{len(bad)} | [{a:.2f}, {b:.2f}] | {false}/{good} | [{c:.2f}, {d:.2f}] | "
                         f"{calls / len(rows):.2f} |")
        lines += ["", ("Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its "
                       "instances):"), "",
                  "| A against B | Instances | Queries where A refuses more | Where B refuses more | p |",
                  "|---|---|---|---|---|"]
        for one, two in (("judge", "llm"), ("llm-or-judge", "llm"), ("judge", next(iter(decided)))):
            for what, keep in (("insufficient", False), ("sufficient", True)):
                sel = [j for j, i in enumerate(rows) if i[3] == keep]
                more, less, pv = mcnemar([decided[one][j] for j in sel], [decided[two][j] for j in sel],
                                         [rows[j][0] for j in sel])
                lines.append(f"| {one} against {two} | {what}, {len(sel)} | {more} | {less} | {pv:.4f} |")
        lines.append("")
    path = RESULTS / experiment / f"gates-{split}{'-judge-adaptive' if judge_setting else ''}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return str(path)
