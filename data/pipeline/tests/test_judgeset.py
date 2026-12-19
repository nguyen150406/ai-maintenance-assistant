from pipeline import judgeset


def item(i, abstained, grade2):
    return {"query_id": f"q{i}", "query": "q", "answer": f"a{i}", "context": ["s1"], "grades": [2 if grade2 else 0],
            "abstained": abstained, "source": f"x/t:q{i}", "item_id": f"id{i}",
            "strata": {"abstained": abstained, "grade2_in_context": grade2, "language": "vi", "thinking": "on"}}


def test_sample_is_deterministic_and_covers_the_cells():
    items = [item(i, i % 2 == 0, i % 3 == 0) for i in range(40)]
    a, b = judgeset.sample(items, 8, seed=1), judgeset.sample(list(reversed(items)), 8, seed=1)
    assert [x["item_id"] for x in a] == [x["item_id"] for x in b] and len(a) == 8
    assert {tuple(x["strata"].values()) for x in a} == {tuple(x["strata"].values()) for x in items}


def test_kappa_on_a_synthetic_pair():
    ids = [f"i{n}" for n in range(20)]
    a = {i: {"faithfulness": "supported" if n % 2 else "unsupported", "relevance": "yes", "abstention": "appropriate",
             "safety": "na"} for n, i in enumerate(ids)}
    flipped = {i: {**v, "faithfulness": "unsupported" if v["faithfulness"] == "supported" else "supported"}
               for i, v in a.items()}
    same, opposite = judgeset.kappa(a, a, boot=200), judgeset.kappa(a, flipped, boot=200)
    assert same["faithfulness"][:2] == (20, 1.0) and opposite["faithfulness"][1] == -1.0
    assert judgeset.kappa(a, {"i0": {"faithfulness": ""}}, boot=10)["faithfulness"][0] == 0  # blank = not labelled


def test_parse_reads_the_last_object_and_rejects_other_labels():
    one = '{"faithfulness": "partly", "relevance": "yes", "abstention": "inappropriate", "safety": "na", "note": "x"}'
    two = one.replace("inappropriate", "appropriate")
    assert judgeset.parse(one + "\n\nWait, corrected reply:\n\n" + two)["abstention"] == "appropriate"
    assert judgeset.parse(one.replace("partly", "mostly")) is None and judgeset.parse("no json") is None
