import json

import pytest

from pipeline.answerdiff import jaccard, noise, spread


def write(tmp_path, source, abstained, live):
    """One run of two queries: answers and record where `noise` looks for them."""
    rows = [{"query_id": f"q-dev-00{n}", "context": ["s1", "s2"], "grades": grades, "abstained": n in abstained,
             "answer": "[NO_ANSWER]" if n in abstained else f"Rút điện rồi vệ sinh lưới lọc [{n}] {source}"}
            for n, grades in ((1, [2, 0]), (2, [1, 0]))]
    for folder, name, text in (("answers", f"{source}.dev.jsonl", "".join(json.dumps(r) + "\n" for r in rows)),
                               ("results", f"{source}.gen.dev.json", json.dumps(
                                   {"system": "s", "model": "claude-haiku-5-5", "prompt": "vi", "k": 2, "effort": "low",
                                    "thinking": "disabled", "live": live, "queries": 2,
                                    "tokens": {"prompt_tokens": 1_000_000, "completion_tokens": 200_000}}))):
        path = tmp_path / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return rows


def test_jaccard_and_spread():
    assert jaccard("Rút điện [1]", "rút  ĐIỆN [1]") == 1.0
    assert jaccard("a b c", "b c d") == 0.5 and jaccard("", "") == 1.0
    runs = [{"q1": {"abstained": True}, "q2": {"abstained": False}}, {"q1": {"abstained": True}, "q2": {"abstained": True}}]
    assert spread(runs) == {"q1": 2, "q2": 1}


def test_noise_counts_abstentions_per_query_over_named_runs(tmp_path):
    write(tmp_path, "a/cached", {1}, live=False)
    write(tmp_path, "b/live-1", {1, 2}, live=True)
    write(tmp_path, "b/live-2", {1}, live=True)
    report = noise("b", ["a/cached", "b/live-1", "b/live-2"], results=tmp_path / "results",
                   answers=tmp_path / "answers").read_text(encoding="utf-8")
    assert "| 2 | `b/live-1` | live | 2 | 001, 002 | 001 | 002 |" in report
    assert "Abstained in all 3 runs: 001. In none: 0 queries. In some: 1 queries (002), 0 of them" in report
    assert "| q-dev-002 | 1 of 3 | 2 | 1 0 |" in report
    assert "Live runs: 4 calls, 2,000,000 tokens in, 400,000 out, 0.400 USD" in report  # 0.10 and 0.50 per million


def test_noise_refuses_runs_with_other_contexts(tmp_path):
    write(tmp_path, "a/cached", set(), live=False)
    rows = write(tmp_path, "b/live-1", set(), live=True)
    rows[0]["context"] = ["s2", "s1"]
    (tmp_path / "answers" / "b/live-1.dev.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    with pytest.raises(SystemExit):
        noise("b", ["a/cached", "b/live-1"], results=tmp_path / "results", answers=tmp_path / "answers")
