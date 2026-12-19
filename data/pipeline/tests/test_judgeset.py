import json

import pytest

from pipeline import judgeset


def item(i, abstained, grade2):
    return {"query_id": f"q{i}", "query": "q", "answer": f"a{i}", "context": ["s1"], "grades": [2 if grade2 else 0],
            "abstained": abstained, "source": f"x/t:q{i}", "item_id": f"id{i}", "content_sha": judgeset.sha(f"a{i}"),
            "strata": {"abstained": abstained, "grade2_in_context": grade2, "language": "vi", "thinking": "on"}}


def test_sample_is_deterministic_and_covers_the_cells():
    items = [item(i, i % 2 == 0, i % 3 == 0) for i in range(40)]
    a, b = judgeset.sample(items, 8, seed=1), judgeset.sample(list(reversed(items)), 8, seed=1)
    assert [x["item_id"] for x in a] == [x["item_id"] for x in b] and len(a) == 8
    assert {tuple(x["strata"].values()) for x in a} == {tuple(x["strata"].values()) for x in items}


def test_pool_reads_only_the_listed_sources_and_thinking_from_the_run_record(tmp_path, monkeypatch):
    monkeypatch.setattr(judgeset, "SOURCES", ("x/sys.model.vi-k5-low-nothink-gate",))
    answers, results = tmp_path / "answers" / "x", tmp_path / "results" / "x"
    answers.mkdir(parents=True)
    results.mkdir(parents=True)
    row = json.dumps({"query_id": "q-dev-001", "query": "may giat", "answer": "a", "context": ["s"], "grades": [2],
                      "abstained": False})
    (answers / "sys.model.vi-k5-low-nothink-gate.dev.jsonl").write_text(row + "\n")
    (answers / "sys.model.not-listed.dev.jsonl").write_text(row + "\n")  # another agent's file in the shared cache
    (results / "sys.model.vi-k5-low-nothink-gate.gen.dev.json").write_text(
        json.dumps({"thinking": "disabled", "index_version": "kb-1"}))
    (got,) = judgeset.pool(tmp_path / "answers", tmp_path / "results")
    assert got["strata"] == {"abstained": False, "grade2_in_context": True, "language": "vi-unaccented",
                             "thinking": "off"} and got["index_version"] == "kb-1"


def test_sheets_follow_the_manifest_and_keep_a_filled_sheet(tmp_path):
    items = [item(i, i % 2 == 0, True) for i in range(6)]
    chosen = judgeset.sample(items, 4)
    path = tmp_path / "manifest.json"
    path.write_text(judgeset.manifest(chosen, 0))
    assert judgeset.resolve(path, items) == chosen
    write = lambda: judgeset.sheets(chosen, 0, tmp_path, tmp_path / "cache", text=lambda c: "passage\ttext")
    assert len(write()) == 3
    m1, m2 = tmp_path / "cache" / "sheet.M1.tsv", tmp_path / "cache" / "sheet.M2.tsv"
    assert set(judgeset.labels(m1)) == {c["item_id"] for c in chosen}
    assert list(judgeset.labels(m1)) != list(judgeset.labels(m2))  # each member has an own order
    assert "a0" not in (tmp_path / "sheet.template.tsv").read_text()  # the committed template holds no text
    m1.write_text(m1.read_text().replace("\t\t\t\t\tM1", "\tsupported\t\t\t\tM1", 1))  # a member labels one row
    assert [p.name for p in write()] == ["sheet.M2.tsv", "sheet.M3.tsv"] and "supported" in m1.read_text()
    with pytest.raises(SystemExit):  # the answer file was rewritten after sampling
        judgeset.resolve(path, [{**i, "content_sha": "changed"} for i in items])


def test_kappa_on_a_synthetic_pair():
    ids = [f"i{n}" for n in range(20)]
    a = {i: {"faithfulness": "supported" if n % 2 else "unsupported", "relevance": "yes", "abstention": "appropriate",
             "safety": "na"} for n, i in enumerate(ids)}
    flipped = {i: {**v, "faithfulness": "unsupported" if v["faithfulness"] == "supported" else "supported"}
               for i, v in a.items()}
    same, opposite = judgeset.kappa(a, a, boot=200), judgeset.kappa(a, flipped, boot=200)
    assert same["faithfulness"][:2] == (20, 1.0) and opposite["faithfulness"][1] == -1.0
    assert judgeset.kappa(a, {"i0": {"faithfulness": ""}}, boot=10)["faithfulness"][0] == 0  # blank = not labelled
    half = {i: flipped[i] if n < 4 else v for n, (i, v) in enumerate(a.items())}
    value, ci = judgeset.kappa(a, half, groups=dict.fromkeys(ids, "one query"), boot=50)["faithfulness"][1:]
    assert 0 < value < 1 and ci == (value, value)  # one query: every resample is the whole set
    assert judgeset.kappa(a, half, boot=50)["faithfulness"][2] != (value, value)  # items resampled without groups
    assert judgeset.misspelt({"i0": {**a["i0"], "safety": "n/a"}}) == [("i0", "safety", "n/a")]


def test_parse_reads_the_last_object_and_rejects_other_labels():
    one = '{"faithfulness": "partly", "relevance": "yes", "abstention": "inappropriate", "safety": "na", "note": "x"}'
    two = one.replace("inappropriate", "appropriate")
    assert judgeset.parse(one + "\n\nWait, corrected reply:\n\n" + two)["abstention"] == "appropriate"
    assert judgeset.parse(one.replace("partly", "mostly")) is None and judgeset.parse("no json") is None


def test_judge_stops_above_the_budget_and_lists_invalid_replies():
    class Fake:
        def __init__(self):
            self.replies = ['{"faithfulness": "na", "relevance": "na", "abstention": "appropriate", "safety": "na"}',
                            "I cannot label this."]

        def chat(self, messages, **params):
            return {"content": self.replies.pop(0), "usage": {"prompt_tokens": 10, "completion_tokens": 5}}

    items = [item(0, True, False), item(1, False, True)]
    with pytest.raises(SystemExit):
        judgeset.judge(items, "claude-sonnet-5-5", max_usd=0.0, llm=Fake(), text=lambda c: "p")
    got = judgeset.judge(items, "claude-haiku-5-5", max_usd=1.0, llm=Fake(), text=lambda c: "p")
    assert list(got["labels"]) == ["id0"] and got["invalid"] == ["id1"]
    assert got["tokens"] == {"prompt_tokens": 20, "completion_tokens": 10} and got["usd"] == round(7e-6, 4)
