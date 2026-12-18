"""Error analysis and abstention signal over the run files of an experiment (evaluation-plan.md, M07.8 and RQ6).

    errors  where each query loses its answer: not in the KB, not retrieved, retrieved too deep for the reranker,
            or retrieved and left below the top 10 by the last stage
    gate    how well a system's own top score tells whether the top k holds an answer (a grade-2 section): AUROC
            and the coverage/accuracy trade-off of a score threshold

Both read the TREC runs and the qrels, so they cost nothing to rerun and never touch KB text.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from . import benchmark
from .common import INDEXES
from .evaluate import RESULTS, read_qrels, strata
from .search import Index, latest

OK, LOW = 3, 10  # an answer in the top 3 is "ok", in the top 10 "low"


def read_scored_run(path: Path) -> dict[str, list[tuple[str, float]]]:
    ranked = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        qid, _, sid, rank, score, _ = line.split()
        ranked[qid].append((int(rank), sid, float(score)))
    return {q: [(s, v) for _, s, v in sorted(r)] for q, r in ranked.items()}


def run_of(folder: Path, tag: str, split: str) -> dict[str, list[tuple[str, float]]]:
    record = json.loads((folder / f"{tag}.{split}.json").read_text(encoding="utf-8"))
    return read_scored_run(folder / record["run_file"])


def first_rank(ranked: list[str], wanted: set[str]) -> int | None:
    return next((i for i, s in enumerate(ranked, 1) if s in wanted), None)


def classify(ranks: dict[str, int | None], first: str, last: str, depth: int) -> str:
    """One label per query from the rank of its best answer after the first stage and after the last stage."""
    final, before = ranks[last], ranks[first]
    if final is not None and final <= OK:
        return "ok"
    if final is not None and final <= LOW:
        return "low"
    if before is None:
        return "not retrieved"
    if first != last and before > depth:
        return "too deep"
    return "ranked low"


def errors(experiment: str, stages: list[str], first: str | None = None, depth: int = 50, split: str = "dev",
           variant: str | None = None, version: str | None = None, results: Path = RESULTS,
           root: Path = benchmark.BENCH, index_path: Path | None = None) -> Path:
    """`stages` are system names in pipeline order (for example bm25, dense, hybrid, reranked hybrid); `first` is the
    stage whose top `depth` the last stage reranks (default: the one before the last)."""
    folder = results / experiment
    suffix = f".{variant}" if variant else ""
    first = first or stages[-2 if len(stages) > 1 else -1]
    last = stages[-1]
    index = Index(index_path or (INDEXES / version if version else latest()))
    qrels = read_qrels(root / "qrels" / f"{split}.qrels")
    runs = {s: run_of(folder, s + suffix, split) for s in stages}
    rows, counts = [], defaultdict(Counter)
    for q in benchmark.queries(split, root, variant):
        qid, rels = q["query_id"], qrels.get(q["query_id"], {})
        best = {s for s, g in rels.items() if g == 2}
        lang = strata(q)["language"]
        if not best:
            label = "no answer in the KB"
            ranks = {s: None for s in stages}
        else:
            ranks = {s: first_rank([sid for sid, _ in runs[s].get(qid, [])], best) for s in stages}
            label = classify(ranks, first, last, depth)
        other = sum(index.sections[s]["language"] != q["language"] for s in best)
        rows.append((qid, lang, q["query_type"], len(best), other, ranks, label))
        counts[label][lang] += 1
    langs = sorted({r[1] for r in rows})
    order = ["ok", "low", "ranked low", "too deep", "not retrieved", "no answer in the KB"]
    lines = [f"# {experiment}: where the answer is lost, {split}{'/' + variant if variant else ''}", "",
             (f"Answer = a grade-2 section. Rank of the best one after each stage; the last stage, `{last}`, reads the "
              f"top {depth} of `{first}`. ok: rank ≤ {OK}. low: rank ≤ {LOW}. ranked low: in reach of the last stage, "
              f"left below {LOW}. too deep: retrieved below the top {depth}. not retrieved: outside the top 100 of "
              f"`{first}`. Ranks count judged sections only (pool depth 10)."), "",
             "| Outcome | " + " | ".join(langs) + " | All |", "|---|" + "---|" * (len(langs) + 1)]
    for label in order:
        if counts[label]:
            lines.append(f"| {label} | " + " | ".join(str(counts[label][g]) for g in langs)
                         + f" | {sum(counts[label].values())} |")
    lines += ["", "| Query | Language | Type | Answers | In another language | "
              + " | ".join(f"`{s}`" for s in stages) + " | Outcome |", "|---|---|---|---|---|" + "---|" * (len(stages) + 1)]
    for qid, lang, kind, n, other, ranks, label in sorted(rows, key=lambda r: (order.index(r[6]), r[0])):
        cells = " | ".join("–" if ranks[s] is None else str(ranks[s]) for s in stages)
        lines.append(f"| {qid} | {lang} | {kind} | {n} | {other} | {cells} | {label} |")
    path = folder / f"errors-{last}{suffix}-{split}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[: 6 + len(order)]))
    return path


def auroc(scores: np.ndarray, labels: np.ndarray) -> float:
    """Probability that a positive scores above a negative (ties count half)."""
    pos, neg = scores[labels], scores[~labels]
    if not len(pos) or not len(neg):
        return float("nan")
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum())
                 / (len(pos) * len(neg)))


def gate(experiment: str, system: str, k: int = 5, split: str = "dev", variants: tuple[str, ...] = (),
         results: Path = RESULTS, root: Path = benchmark.BENCH, n: int = 10000, seed: int = 0,
         answers: Path | None = None, signal: str | None = None) -> Path:
    """Signal: the system's top score (for a reranked run, the cross-encoder score of its best section), or with
    `signal` ("experiment/system") the top score of another run, for a last stage that gives no usable score (an
    LLM reranker's scores are only its ranks). Label:
    sufficient = a grade-2 section in the top k. The query variants add instances of the same queries, so the
    bootstrap resamples queries, not instances. With `answers` (a `pipeline generate` jsonl on the same run), also
    the gate that answers only when the LLM did not write [NO_ANSWER] and the top score passes the threshold."""
    folder = results / experiment
    qrels = read_qrels(root / "qrels" / f"{split}.qrels")
    items = []  # (query_id, variant, top score, sufficient, share of the top k that is judged)
    for variant in (None, *variants):
        tag = f".{variant}" if variant else ""
        run = run_of(folder, system + tag, split)
        score = run if not signal else run_of(results / signal.split("/")[0], signal.split("/")[1] + tag, split)
        for q in benchmark.queries(split, root, variant):
            hits = run.get(q["query_id"], [])
            if not hits or not score.get(q["query_id"]):
                continue
            rels = qrels.get(q["query_id"], {})
            top = [s for s, _ in hits[:k]]
            items.append((q["query_id"], variant or "", score[q["query_id"]][0][1], any(rels.get(s) == 2 for s in top),
                          sum(s in rels for s in top) / k))
    scores = np.array([i[2] for i in items])
    labels = np.array([i[3] for i in items])
    qids = sorted({i[0] for i in items})
    rows_of = {q: [j for j, i in enumerate(items) if i[0] == q] for q in qids}
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n // 10):  # resample queries with their variants
        rows = [j for q in rng.choice(qids, size=len(qids)) for j in rows_of[q]]
        boots.append(auroc(scores[rows], labels[rows]))
    lo, hi = np.nanquantile(boots, [0.025, 0.975])
    lines = [(f"# {experiment}: can `{system}` tell when its top {k} holds no answer? ({split}"
              f"{''.join(', ' + v for v in variants)}{', signal: ' + signal if signal else ''})"), "",
             (f"{len(items)} instances of {len(qids)} queries; sufficient (a grade-2 section in the top {k}): "
              f"{int(labels.sum())} ({labels.mean():.0%}); judged@{k} {np.mean([i[4] for i in items]):.2f}. "
              f"Signal: the top score{' of ' + signal if signal else ''}. AUROC {auroc(scores, labels):.3f}, 95% CI [{lo:.3f}, {hi:.3f}] "
              "(bootstrap over queries)."), "",
             "Answer only when the top score is at least the threshold:", "",
             ("| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | "
              "Sufficient refused |"), "|---|---|---|---|---|"]
    def row(t: float, quantile: float, answered: np.ndarray, labels: np.ndarray) -> str:
        return (f"| {t:.4f} ({quantile:.0%}) | {answered.mean():.0%} | {labels[answered].mean():.0%} | "
                f"{(~labels & ~answered).sum()}/{(~labels).sum()} | {(labels & ~answered).sum()}/{labels.sum()} |")

    quantiles = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
    lines += [row(float(np.quantile(scores, q)), q, scores >= np.quantile(scores, q), labels) for q in quantiles]
    if answers:
        llm = {r["query_id"]: not r["abstained"] for r in map(json.loads, answers.read_text("utf-8").splitlines())}
        base = [j for j, i in enumerate(items) if not i[1] and i[0] in llm]  # the split's own queries
        s, lab = scores[base], labels[base]
        said = np.array([llm[items[j][0]] for j in base])
        lines += ["", (f"With the LLM's abstention (`{answers.name}`, {len(base)} queries): answer only when the LLM "
                       "answered and the top score is at least the threshold. 0% = the LLM alone."), "",
                  lines[-len(quantiles) - 2], lines[-len(quantiles) - 1]]
        lines += [row(float(np.quantile(s, q)), q, said & (s >= np.quantile(s, q)), lab) for q in quantiles]
    path = folder / (f"gate-{system}-top{k}-{split}{''.join('+' + v for v in variants)}"
                     f"{'-signal-' + signal.split('/')[1] if signal else ''}"
                     f"{'-answers-' + answers.stem.removesuffix(f'.{split}').split('.')[-1] if answers else ''}.md")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return path
