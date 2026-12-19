import pytest

from pipeline.leaveout import leave_relevant_out, refuse, unjudged_in_top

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
    assert refuse(0.9, 0.5, judge(True), "judge")
    assert refuse(0.9, 0.5, judge(True), "or") and not refuse(0.9, 0.5, judge(False), "or")
    assert not refuse(0.4, 0.5, judge(False), "and") and refuse(0.4, 0.5, judge(True), "and")
    assert refuse(0.45, 0.5, judge(True), "band", 0.1) and not refuse(0.45, 0.5, judge(False), "band", 0.1)
    assert len(calls) == 7
    assert refuse(0.4, 0.5, judge(False), "or") and not refuse(0.9, 0.5, judge(True), "and")  # short-circuit
    assert refuse(0.1, 0.5, judge(False), "band", 0.1) and not refuse(0.9, 0.5, judge(True), "band", 0.1)
    assert len(calls) == 7
    with pytest.raises(ValueError):
        refuse(0.4, 0.5, judge(True), "xor")


def test_threshold_separates_and_wilson_brackets_the_rate():
    from pipeline.leaveout import threshold, wilson

    assert 1.0 < threshold([0.0, 1.0, 2.0, 3.0], [False, False, True, True]) < 2.0
    lo, hi = wilson(3, 5)
    assert 0.2 < lo < 0.6 < hi < 0.9


def test_threshold_under_a_cap_refuses_no_more_sufficient_than_allowed():
    from pipeline.leaveout import threshold

    scores, ok = [0.0, 1.0, 1.5, 2.0, 3.0], [False, True, False, True, True]
    assert threshold(scores, ok, cap=0.0) == 0.5  # the highest cut that refuses no sufficient one
    assert 1.5 < threshold(scores, ok, cap=0.34) < 2.0


def test_mcnemar_counts_discordant_queries_and_gives_the_exact_p():
    from pipeline.leaveout import mcnemar

    a, b = [True, True, True, False, True], [False, False, True, True, False]
    assert mcnemar(a, b, ["q1", "q2", "q3", "q4", "q5"]) == (3, 1, 0.625)
    assert mcnemar(a, b, ["q1", "q1", "q3", "q4", "q4"]) == (1, 0, 1.0)  # q4's two instances cancel out
    assert mcnemar([True], [True], ["q1"]) == (0, 0, 1.0)
