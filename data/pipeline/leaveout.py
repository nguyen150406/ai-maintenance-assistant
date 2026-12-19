"""G5 combined gate (AMA-144): contexts that are insufficient by construction, and the refusal decision.

    leave_relevant_out  drop every section graded >= 1 from a scored run, so the next top k holds no answer; the
                        result has the shape of `analysis.read_scored_run`, so `evaluate.write_run` turns it back
                        into a run file that `gate` and `generate` read
    refuse              one decision for the gates compared: score threshold, judge, OR, AND, judge in a band
"""
from __future__ import annotations

from collections.abc import Callable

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
