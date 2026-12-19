from pipeline import crag, evaluate
from pipeline.search import Index
from pipeline.tests.test_evaluate import setup  # noqa: F401 (the tiny index fixture)


def test_corrective_round_triggers_under_the_threshold_and_merges():
    calls = []

    def run(q):  # the score rises with every alternative searched
        alts = list(q.get("alternatives", ()))
        return [("s1", 1.0 + len(alts)), *((a, 0.5) for a in alts)]

    def rewrite(text, ranked):
        calls.append(ranked[0][1])
        return ["alt-a", text] if len(calls) == 1 else ["alt-a", "alt-b"]  # the query itself and repeats are dropped

    q = {"query_id": "q1", "text": "máy giặt không vắt"}
    assert crag.corrective(run, rewrite, q, threshold=1.0) == ([("s1", 1.0)], [])  # strong enough: no call
    assert not calls
    ranked, log = crag.corrective(run, rewrite, q, threshold=2.5, rounds=2)
    assert calls == [1.0, 2.0] and [e["alternatives"] for e in log] == [["alt-a"], ["alt-b"]]
    assert ranked == [("s1", 3.0), ("alt-a", 0.5), ("alt-b", 0.5)]
    calls.clear()
    assert len(crag.corrective(run, rewrite, q, threshold=2.5, rounds=1)[1]) == 1  # one round: stops at 2.0
    assert "alternatives" not in q


def test_crag_system_fuses_the_alternative_query(setup):  # noqa: F811
    _, kw = setup
    index = Index(kw["index_path"])

    class Stub:
        model = "stub"

        def rewrite(self, query, titles):
            assert titles and all(isinstance(t, str) for t in titles)
            return ["clogged drain pump filter"]

    cfg = {"depth": 100, "filters": "none", "retrievers": [{"mode": "bm25", "analyzer": "syllable+fold"}]}
    q = {"query_id": "q1", "text": "không xả nước", "language": "vi"}
    base = evaluate.System(cfg, index).run(q)
    assert "src:t-ifixit-wm#s0001" not in [s for s, _ in base]
    system = crag.CragSystem({**cfg, "crag": {"threshold": float("inf")}}, index, rewriter=Stub())
    merged = [s for s, _ in system.run(q)]
    assert "src:t-ifixit-wm#s0001" in merged and {s for s, _ in base} <= set(merged)
    assert system.crag["rounds"]["q1"][0]["alternatives"] == ["clogged drain pump filter"]
    never = crag.CragSystem({**cfg, "crag": {"threshold": float("-inf")}}, index, rewriter=Stub())
    assert never.run(q) == base and not never.crag["rounds"]
    # a later LLM stage reads the final candidates once; the trigger reads the first stage's score. dry: nothing is sent
    staged = {**cfg, "rerank": {"model": "fake-ce", "top_n": 3}, "rerank2": {"model": "claude-haiku-5-5", "top_n": 3}}
    for threshold, corrected in ((0.5, False), (99, True)):  # the fake cross-encoder scores "không xả nước" 3
        system = crag.CragSystem({**staged, "crag": {"threshold": threshold}}, index, kw["make_embedder"],
                                 kw["make_reranker"], rewriter=Stub(), dry=True, rerank_cache=False)
        ranked = [s for s, _ in system.run(q)]
        assert bool(system.crag["rounds"]) is corrected and ("src:t-ifixit-wm#s0001" in ranked) is corrected
        assert [(c["what"], c["new"]) for c in system.crag["calls"]] == [("rerank2", True)]
