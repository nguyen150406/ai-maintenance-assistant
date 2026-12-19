import json

import pytest

from pipeline.analysis import run_of
from pipeline.evaluate import write_run
from pipeline.leaveout import (
    answer_files,
    collect,
    leave_relevant_out,
    mcnemar,
    refuse,
    threshold,
    unjudged_in_top,
    wilson,
    write,
)

RUN = {"q1": [("a", 3.0), ("b", 2.0), ("c", 1.0), ("d", 0.5)], "q2": [("a", 1.0)]}
QRELS = {"q1": {"a": 2, "b": 0, "c": 1}}  # d is unjudged; q2 has no judgments


def test_leave_relevant_out_drops_graded_sections_and_keeps_order_and_scores():
    out = leave_relevant_out(RUN, QRELS)
    assert out == {"q1": [("b", 2.0), ("d", 0.5)], "q2": [("a", 1.0)]}
    assert unjudged_in_top(out, QRELS) == 2  # d for q1, a for q2
    assert leave_relevant_out(RUN, QRELS, judged_only=True) == {"q1": [("b", 2.0)], "q2": []}


def test_refuse_combines_the_threshold_and_the_judge_and_calls_the_judge_only_when_needed():
    calls = []

    def judge(says: bool):
        return lambda: calls.append(says) or says

    assert refuse(0.4, 0.5) and not refuse(0.5, 0.5)
    assert refuse(0.9, 0.5, mode="llm", llm=True) and not refuse(0.1, 0.5, mode="llm")
    assert refuse(0.9, 0.5, judge(True), "judge")
    assert refuse(0.9, 0.5, judge(True), "or") and not refuse(0.9, 0.5, judge(False), "or")
    assert not refuse(0.4, 0.5, judge(False), "and") and refuse(0.4, 0.5, judge(True), "and")
    assert refuse(0.45, 0.5, judge(True), "band", 0.1) and not refuse(0.45, 0.5, judge(False), "band", 0.1)
    assert refuse(0.9, 0.5, judge(True), "llm-or-judge") and not refuse(0.1, 0.5, judge(False), "llm-or-judge")
    assert len(calls) == 9
    assert refuse(0.4, 0.5, judge(False), "or") and not refuse(0.9, 0.5, judge(True), "and")  # short-circuit
    assert refuse(0.1, 0.5, judge(False), "band", 0.1) and not refuse(0.9, 0.5, judge(True), "band", 0.1)
    assert refuse(0.9, 0.5, judge(False), "llm-or-judge", llm=True)  # the LLM abstained: no judge call
    assert len(calls) == 9
    with pytest.raises(ValueError):
        refuse(0.4, 0.5, judge(True), "xor")


def test_threshold_separates_and_wilson_brackets_the_rate():
    assert 1.0 < threshold([0.0, 1.0, 2.0, 3.0], [False, False, True, True]) < 2.0
    lo, hi = wilson(3, 5)
    assert 0.2 < lo < 0.6 < hi < 0.9


def test_threshold_under_a_cap_refuses_no_more_sufficient_than_allowed():
    scores, ok = [0.0, 1.0, 1.5, 2.0, 3.0], [False, True, False, True, True]
    assert threshold(scores, ok, cap=0.0) == 0.5  # the highest cut that refuses no sufficient one
    assert 1.5 < threshold(scores, ok, cap=0.34) < 2.0


def test_mcnemar_counts_discordant_queries_and_gives_the_exact_p():
    a, b = [True, True, True, False, True], [False, False, True, True, False]
    assert mcnemar(a, b, ["q1", "q2", "q3", "q4", "q5"]) == (3, 1, 0.625)
    assert mcnemar(a, b, ["q1", "q1", "q3", "q4", "q4"]) == (1, 0, 1.0)  # q4's two instances cancel out
    assert mcnemar([True], [True], ["q1"]) == (0, 0, 1.0)


def bench(tmp_path):
    """A source run of one system on two queries, with its record and the qrels."""
    results, root = tmp_path / "results", tmp_path / "bench"
    write_run(results / "src" / "runs" / "dev" / "sys-v1.run", "sys", RUN)
    (results / "src" / "sys.dev.json").write_text(json.dumps(
        {"run_file": "runs/dev/sys-v1.run", "git": {"commit": "abc", "dirty": True}, "index": {"version": "v1"}}))
    (root / "qrels").mkdir(parents=True)
    (root / "qrels" / "dev.qrels").write_text("q1 0 a 2\nq1 0 b 0\nq1 0 c 1\nq1 0 d 0\nq2 0 a 0\n")
    return results, root


def test_write_gives_a_link_and_a_leave_relevant_out_run_that_run_of_reads(tmp_path):
    results, root = bench(tmp_path)
    tags = write("mine", "src/sys", repeat="r2", k=1, results=results, root=root)
    assert tags == ["sys", "sys-lro", "sys-r2", "sys-lro-r2"]
    for extra in ("", "-r2"):
        assert run_of(results / "mine", f"sys{extra}", "dev") == RUN
        assert run_of(results / "mine", f"sys-lro{extra}", "dev") == {"q1": [("b", 2.0), ("d", 0.5)], "q2": [("a", 1.0)]}
    record = json.loads((results / "mine" / "sys-lro.dev.json").read_text())
    assert record["source_git"] == {"commit": "abc", "dirty": True} and record["index"] == {"version": "v1"}
    assert (record["unjudged_in_top_k"], record["top_section_unchanged"]) == (0, 1)  # q2 keeps its top section
    assert record["top_k_unchanged"] == 1  # so q2's leave-relevant-out context is its real context
    assert record["source_rank_of_kth"] == {"median": 1.5, "max": 2}


def test_collect_reads_only_the_listed_answer_files_and_stops_when_one_is_missing(tmp_path):
    results, root = bench(tmp_path)
    (root / "dev.jsonl").write_text('{"query_id": "q1", "text": "a"}\n{"query_id": "q2", "text": "b"}\n')
    (root / "variants").mkdir()
    (root / "variants" / "dev.nodiac.jsonl").write_text('{"query_id": "q1", "text": "a", "language": "vi"}\n')
    (results / "mine").mkdir()
    files = answer_files("mine", answers=tmp_path / "answers")
    assert len(files) == 2 * (5 + 3) and all(p.parent == tmp_path / "answers" / "mine" for p in files.values())
    for (tag, _), path in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        ids = ["q1"] if tag.endswith(".nodiac") else ["q1", "q2"]
        path.write_text("".join(json.dumps({"query_id": q, "abstained": q == "q1"}) + "\n" for q in ids))
    (tmp_path / "answers" / "mine" / "stray.dev.jsonl").write_text("not read\n")
    out = json.loads(collect("mine", results=results, root=root, answers=tmp_path / "answers").read_text())
    assert out["k6-haiku-n20-lro"]["judge-adaptive-r2"] == ["q1"] and set(out["k6-haiku-n20.nodiac"]) == {
        "llm", "judge-off", "judge-adaptive"}
    files["k6-haiku-n20", "llm"].unlink()
    with pytest.raises(SystemExit):
        collect("mine", results=results, root=root, answers=tmp_path / "answers")


def test_compare_counts_refusals_judge_calls_cost_and_discordant_queries_end_to_end(tmp_path, monkeypatch):
    """Three queries, k = 1. q1: sufficient. q2: a grade-1 section on top. q3: a grade-0 section on top, so its
    leave-relevant-out list is its real list and must not be counted twice."""
    from pipeline import leaveout

    monkeypatch.setattr(leaveout, "RUNS", {None: leaveout.RUNS[None]})
    results, root, answers = tmp_path / "results", tmp_path / "bench", tmp_path / "answers"
    (root / "qrels").mkdir(parents=True)
    (root / "qrels" / "dev.qrels").write_text("q1 0 a 2\nq1 0 b 0\nq2 0 a 1\nq2 0 b 2\nq2 0 c 0\nq3 0 a 0\nq3 0 b 0\n")
    (root / "dev.jsonl").write_text("".join(json.dumps({"query_id": q, "text": q}) + "\n" for q in ("q1", "q2", "q3")))
    runs = {"k6-llm-rerank/k6-haiku-n20": {q: [("a", 3.0), ("b", 2.0), ("c", 1.0)] for q in ("q1", "q2", "q3")},
            "g5-score-signal/g5-minilm-stage": {"q1": [("a", 5.0), ("b", 1.0)], "q2": [("a", 0.5), ("b", 0.4), ("c", 0.1)],
                                                "q3": [("a", -1.0), ("b", -2.0)]}}
    for source, run in runs.items():
        exp, system = source.split("/")
        write_run(results / exp / "runs" / "dev" / f"{system}.run", system, run)
        (results / exp / f"{system}.dev.json").write_text(json.dumps({"run_file": f"runs/dev/{system}.run"}))
        write("mine", source, k=1, results=results, root=root)
    refused = {"llm": {"q3"}, "judge-off": {"q2", "q3"}, "judge-adaptive": {"q2", "q3"}}
    for (tag, gate), path in answer_files("mine", answers=answers).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        said = {"q1", "q2", "q3"} if "lro" in tag and "adaptive" in gate else refused[gate.removesuffix("-r2")]
        path.write_text("".join(json.dumps({"query_id": q, "abstained": q in said}) + "\n" for q in ("q1", "q2", "q3")))
    for tag in ("k6-haiku-n20", "k6-haiku-n20-lro"):
        for setting in leaveout.SETTINGS.values():
            (results / "mine" / f"{tag}.{leaveout.MODEL}.{setting}.gen.dev.json").write_text(json.dumps(
                {"queries": 3, "tokens": {"prompt_tokens": 6000, "completion_tokens": 0},
                 "latency_ms": {"p50": 1, "p95": 2}}))
    collect("mine", results=results, root=root, answers=answers)
    report = leaveout.compare("mine", k=1, n=50, results=results, root=root).read_text()
    real, both = report.split("## Real dev + leave-relevant-out")
    assert "## Real dev: 3 instances of 3 queries, 2 insufficient (0 synthetic)" in real
    assert "counted once, as real: 1." in real
    assert "| (b) LLM `[NO_ANSWER]` | 1/2 |" in real and "| q2 | 1 | 0.50 |" in real
    assert ": 5 instances of 3 queries, 4 insufficient (2 synthetic)" in both
    assert "| (b) LLM `[NO_ANSWER]` | 1/4 | [0.05, 0.70] | 0/1 | [0.00, 0.79] | 0.00 | 0.00 |" in both
    assert "| (c) judge, adaptive thinking | 4/4 | [0.51, 1.00] | 0/1 | [0.00, 0.79] | 1.00 | 0.20 |" in both
    assert "| (g) LLM OR judge, adaptive thinking | 4/4 | [0.51, 1.00] | 0/1 | [0.00, 0.79] | 0.80 | 0.16 |" in both
    assert ("| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 4 | 3 | 2 | 0 | 0.5000 | "
            "1.0000 |" in both)  # Holm over the 16 tests of the table
    assert "| (b) LLM `[NO_ANSWER]` against (b) LLM `[NO_ANSWER]`, second run | insufficient, 4 | 0 | 0 | 0 |" in both
