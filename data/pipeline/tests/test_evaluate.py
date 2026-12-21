import json
import math

import numpy as np
import pytest
import yaml

from pipeline import analysis, evaluate, generate
from pipeline.build import build
from pipeline.llm import LLM
from pipeline.models import (
    BigramRestorer,
    Embedder,
    Reranker,
    Restorer,
    Seq2Seq,
    Translator,
)
from pipeline.search import Index
from pipeline.tests.conftest import CONFIG, fake_encoder
from pipeline.tests.test_benchmark import QUERIES

QRELS = "q-dev-001 0 src:t-samsung-wm#s0001 2\nq-dev-001 0 src:t-samsung-wm#s0002 0\n" \
        "q-dev-002 0 src:t-ifixit-wm#s0001 2\nq-dev-002 0 card:washer:t-no-water#s0001 1\n"
SYSTEMS = {
    "bm25": {"retrievers": [{"mode": "bm25", "analyzer": "syllable+fold"}]},
    "hybrid": {"retrievers": [{"mode": "bm25", "analyzer": "syllable+fold"}, {"mode": "dense", "model": "fake"}],
               "fusion": {"method": "cc", "weights": [0.5, 0.5]}, "filters": "slots",
               "rerank": {"model": "fake-ce", "top_n": 3}},
}


def overlap(pairs):
    return [len(set(a.lower().split()) & set(b.lower().split())) for a, b in pairs]


@pytest.fixture
def setup(kb_root, tmp_path):
    root = tmp_path / "bench"
    (root / "qrels").mkdir(parents=True)
    (root / "dev.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in QUERIES), encoding="utf-8")
    (root / "qrels" / "dev.qrels").write_text(QRELS)
    paths = []
    for name, cfg in SYSTEMS.items():
        paths.append(tmp_path / f"{name}.yaml")
        paths[-1].write_text(yaml.safe_dump(cfg))
    cache = tmp_path / "cache"
    kw = {"root": root, "results": tmp_path / "results", "index_path": build(CONFIG, kb_root, tmp_path / "idx",
                                                                           encoder=fake_encoder()),
          "make_embedder": lambda **k: Embedder(k["model"], revision="test", cache=cache / "emb",
                                                encoder=fake_encoder()[0]),
          "make_reranker": lambda **k: Reranker(k["model"], revision="test", cache=k.get("cache", cache / "rr"),
                                                scorer=overlap)}
    return paths, kw


def test_query_metrics_follow_trec_eval():
    m = evaluate.query_metrics(["c", "a", "z", "b"], {"a": 2, "b": 1, "c": 0, "x": 2})
    idcg = 2 + 2 / math.log2(3) + 1 / math.log2(4)
    assert m["ndcg@10"] == pytest.approx((2 / math.log2(3) + 1 / math.log2(5)) / idcg)
    assert (m["recall@10"], m["strict_recall@10"], m["mrr@10"], m["p@5"], m["judged@10"]) == \
        pytest.approx((2 / 3, 1 / 2, 1 / 2, 2 / 5, 3 / 10))
    assert m["map@100"] == pytest.approx((1 / 2 + 2 / 4) / 3)  # relevant at ranks 2 and 4, 3 relevant in all
    # set precision/F1 over what was returned: 2 relevant of 4 returned, 2 of 3 relevant found
    assert (m["p@10"], m["f1@10"], m["p@100"]) == pytest.approx((1 / 2, 2 * (1 / 2) * (2 / 3) / (1 / 2 + 2 / 3), 1 / 2))
    deep = evaluate.query_metrics([f"n{i}" for i in range(14)] + ["a"], {"a": 1})  # relevant at rank 15
    assert (deep["recall@10"], deep["recall@20"], deep["recall@100"]) == (0.0, 1.0, 1.0)
    none = evaluate.query_metrics(["a"], {"a": 0})  # no relevant section: left out of the means
    assert none["ndcg@10"] is None and none["judged@10"] == pytest.approx(0.1)
    # recall over the relevant sections written in another language than the query
    assert m["xl_recall@10"] is None  # the query has none
    xl = evaluate.query_metrics(["a", "c"] + [f"n{i}" for i in range(20)] + ["b"], {"a": 2, "b": 1, "c": 0}, {"b", "c"})
    assert (xl["xl_recall@10"], xl["xl_recall@50"]) == (0.0, 1.0)


def test_statistics():
    d = np.array([0.1, 0.2, 0.15, 0.3, 0.05] * 6)
    assert evaluate.randomization(d) < 0.01 and evaluate.randomization(np.zeros(8)) == 1.0
    lo, hi = evaluate.bootstrap(d)
    assert lo < d.mean() < hi
    assert evaluate.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert evaluate.fuse([[("a", 3.0, 0), ("b", 1.0, 1)], [("b", 0.9, 1)]], "rrf", 60)[0][0] == "b"


def test_eval_writes_runs_metrics_and_provenance(setup, capsys):
    paths, kw = setup
    records = evaluate.evaluate(paths, "dev", experiment="exp", **kw)
    assert [r["tag"] for r in records] == ["bm25", "hybrid"]
    folder = kw["results"] / "exp"
    run = (folder / records[0]["run_file"]).read_text().splitlines()
    _, q0, sid, rank, _, tag = run[0].split()
    assert (q0, rank, tag) == ("Q0", "1", "bm25") and sid.startswith(("src:", "card:"))
    hybrid = records[1]
    assert hybrid["models"] == {"dense:fake": "test", "rerank:fake-ce": "test"}
    assert hybrid["metrics"]["all"]["ndcg@10"]["n"] == 2 and hybrid["qrels_sha256"]
    assert set(hybrid["metrics"]["by"]["language"]) == {"vi+", "en"}
    assert hybrid["latency_ms"]["mode"] == "cached" and (folder / "summary.csv").exists()

    again = evaluate.evaluate(paths[1:], "dev", experiment="exp", **kw)[0]  # scores come from the caches
    assert again["latency_ms"]["rerank_cache_hits"] > 0 and again["per_query"] == hybrid["per_query"]
    timed = evaluate.evaluate(paths[1:], "dev", experiment="exp", latency=True, **kw)[0]
    assert timed["latency_ms"]["mode"] == "measured" and timed["latency_ms"]["rerank_cache_hits"] == 0

    path = evaluate.compare("exp", "bm25", metric="ndcg@10", by="language", results=kw["results"], root=kw["root"])
    text = path.read_text()
    assert "| hybrid |" in text and "Holm" in text and "Δ by language" in text


def test_test_split_is_scored_once(setup):
    paths, kw = setup
    with pytest.raises(SystemExit, match="--final"):
        evaluate.evaluate(paths, "test", **kw)


def test_embedder_encodes_each_passage_once(tmp_path):
    calls = []

    def encode(texts):
        calls.append(len(texts))
        return fake_encoder()[0](texts)

    emb = Embedder("fake", revision="r1", passage_prefix="passage: ", cache=tmp_path, encoder=encode)
    first = emb.encode_passages(["một", "hai", "một"])
    assert calls == [2] and np.allclose(first[0], first[2])
    fresh = Embedder("fake", revision="r1", passage_prefix="passage: ", cache=tmp_path, encoder=encode)
    assert np.allclose(fresh.encode_passages(["hai", "một"]), first[[1, 0]]) and calls == [2]
    Embedder("fake", revision="r2", passage_prefix="passage: ", cache=tmp_path, encoder=encode).encode_passages(["một"])
    assert calls == [2, 1]  # a new model revision never reuses old vectors


def test_compare_posts_rows_to_jira(setup, monkeypatch):
    from pipeline import jira
    paths, kw = setup
    evaluate.evaluate(paths, "dev", experiment="exp", **kw)
    calls = []

    def send(method, path, body=None):
        calls.append((path, body))
        return {"issues": [{"key": "AMA-9", "fields": {"summary": "hybrid candidate (hybrid)"}}]} if method == "GET" else {}

    monkeypatch.setattr(jira, "request", send)
    evaluate.compare("exp", "bm25", jira="AMA-8", results=kw["results"], root=kw["root"])
    sub = next(b["body"] for p, b in calls if p == "/rest/api/2/issue/AMA-9/comment")
    assert "||System||" in sub and "| hybrid |" in sub


def test_cv_scores_each_fold_with_a_setting_chosen_without_it(tmp_path):
    folder = tmp_path / "r2"
    folder.mkdir()
    qids = [f"q-dev-{i:03d}" for i in range(1, 21)]
    fold0 = {qids[i] for k, i in enumerate(np.random.default_rng(0).permutation(20)) if k % 5 == 0}  # cv's folds
    # k2.0 is perfect on the 4 queries of fold 0 and 0.55 elsewhere: its mean (0.64) beats k0.9 (0.6) only with fold 0
    scores = {"r2-k1.5": {q: 0.5 for q in qids}, "r2-k0.9": {q: 0.6 for q in qids},
              "r2-k2.0": {q: 1.0 if q in fold0 else 0.55 for q in qids}}
    for tag, s in scores.items():
        (folder / f"{tag}.dev.json").write_text(json.dumps({"tag": tag, "per_query": {q: {"ndcg@10": v} for q, v in s.items()}}))
    (folder / "r2-k2.0.nodiac.dev.json").write_text(json.dumps({"tag": "r2-k2.0.nodiac", "variant": "nodiac", "per_query": {}}))
    out = evaluate.cv("r2", "r2-k*", "r2-k1.5", folds=5, results=tmp_path, n=200).read_text()
    assert "Setting chosen most often: r2-k2.0 (4 of 5 folds" in out
    assert "| 1 | 4 | r2-k0.9 | 0.6000 | 0.5000 |" in out  # fold 0 is scored by a setting chosen without it
    assert "| 0.5600 | 0.5000 | +0.0600 |" in out  # a leaky choice would score 0.64


def test_language_and_diacritics_options(setup):
    _, kw = setup
    index = Index(kw["index_path"])
    unaccented = {"query_id": "q1", "text": "do giat don mot phia lam may khong vat", "language": "vi"}
    dense = {"mode": "dense", "model": "fake"}

    def system(cfg, **extra):
        return evaluate.System({"depth": 100, "filters": "none", **cfg}, index, kw["make_embedder"],
                               kw["make_reranker"], **extra)

    # split: one ranking per language, so the best section of each language shares the top
    top = system({"retrievers": [{**dense, "split": "language"}]}).run(unaccented)[:2]
    assert {index.sections[s]["language"] for s, _ in top} == {"vi", "en"}
    # center: after the shift every language has the same centroid
    v = fake_encoder()[0]([c["text"] for c in index.chunks])
    langs = np.array([c["language"] for c in index.chunks])
    shifted = v - evaluate.language_offsets(v, langs)
    assert np.allclose(shifted[langs == "vi"].mean(axis=0), shifted[langs == "en"].mean(axis=0), atol=1e-6)
    assert system({"retrievers": [{**dense, "center": "language", "folded": True}]}).run(unaccented)
    # folded: a query typed without diacritics meets the copy of the chunk without diacritics
    plain = dict(system({"retrievers": [dense]}).run(unaccented))
    folded = system({"retrievers": [{**dense, "folded": True}]}).run(unaccented)
    assert folded[0][0] == "src:t-samsung-wm#s0002" and folded[0][1] > plain["src:t-samsung-wm#s0002"]
    # translate: BM25 also reads each chunk's translation, so a Vietnamese query reaches the English guide
    mt = Translator("fake-mt", revision="test", cache=None,
                    generator=lambda texts: ["bơm xả tắc" if "drain pump" in t else "x" for t in texts])
    lexical = {"mode": "bm25", "analyzer": "syllable+fold", "translate": {"model": "fake-mt"}}
    translated = system({"retrievers": [lexical]}, make_translator=lambda **k: mt)
    assert translated.run({"query_id": "q2", "text": "bơm xả tắc", "language": "vi"})[0][0] == "src:t-ifixit-wm#s0001"
    assert translated.models == {"translate:fake-mt": "test"}
    # query translate: the query in the other language is searched too, so plain BM25 reaches the English guide
    qmt = Translator("fake-mt", revision="test", cache=None,
                     generator=lambda texts: ["drain pump" if "bơm" in t else "x" for t in texts])
    crossed = system({"retrievers": [{"mode": "bm25", "analyzer": "syllable+fold"}],
                      "query": {"translate": {"model": "fake-mt", "only": "vi"}}}, make_translator=lambda **k: qmt)
    assert crossed.run({"query_id": "q2", "text": "bơm xả tắc", "language": "vi"})[0][0] == "src:t-ifixit-wm#s0001"
    assert crossed.translations == {"q2": "drain pump"}
    assert crossed.run({"query_id": "q3", "text": "drain pump", "language": "en"}) and "q3" not in crossed.translations
    # rerank2: a second cross-encoder reorders only the top of the first one's ranking
    bm25 = {"mode": "bm25", "analyzer": "syllable+fold"}
    one = system({"retrievers": [bm25], "rerank": {"model": "fake-ce", "top_n": 5}})
    two = system({"retrievers": [bm25], "rerank": {"model": "fake-ce", "top_n": 5},
                  "rerank2": {"model": "fake-ce", "top_n": 2}})
    q = {"query_id": "q2", "text": "bơm xả tắc", "language": "vi"}
    first, second = one.run(q), two.run(q)
    assert set(two.models) == {"rerank:fake-ce", "rerank2:fake-ce"} and first[2:] == second[2:]
    # restore: the query gets its diacritics back; both wordings are searched (fuse) or only the restored one
    text = "đồ giặt dồn một phía làm máy không vắt"
    rs = Restorer("fake-vit5", revision="test", cache=None, generator=lambda texts: [text for _ in texts])
    for mode in ("fuse", "replace"):
        restored = system({"retrievers": [dense], "query": {"restore": {"model": "fake-vit5", "mode": mode}}},
                          make_restorer=lambda **k: rs)
        hits = restored.run(unaccented)
        assert restored.rewrites == {"q1": text}
        assert mode == "fuse" or hits[0][0] == "src:t-samsung-wm#s0002"  # replace: only the restored wording
    with pytest.raises(SystemExit, match="fusion weights"):
        system({"retrievers": [{**dense, "split": "language"}], "fusion": {"weights": [1.0]}}).run(unaccented)


def test_restorer_changes_only_diacritics():
    rs = Restorer("fake-vit5", revision="test", cache=None,
                  generator=lambda texts: ["máy giặt lg báo 0E" if t == "may giat lg bao OE" else "một hai" for t in texts])
    assert rs.restore("may giat lg bao OE") == "máy giặt lg báo OE"  # the code stays as typed
    assert rs.restore("máy giặt lg báo OE") is None and rs.restore("washer won't drain water") is None
    assert rs.restore("may giat khong vat nuoc") is None  # the model changed the number of words: keep the query


def test_seq2seq_generates_each_text_once(tmp_path):
    calls = []

    def generate(texts):
        calls.append(sorted(texts))
        return [t.upper() for t in texts]

    assert Seq2Seq("fake", revision="r1", cache=tmp_path, generator=generate).generate(["b", "a", "b"]) == ["B", "A", "B"]
    assert Seq2Seq("fake", revision="r1", cache=tmp_path, generator=generate).generate(["a"]) == ["A"]
    assert calls == [["a", "b"]]
    mt = Translator("VietAI/envit5-translation", revision="r1", cache=None,
                    generator=lambda texts: ["vi: " + t.removeprefix("en: ").upper() for t in texts])
    assert mt.translate(["Title > Row\n---\nFirst. Second."], ["en"]) == ["TITLE > ROW\n---\nFIRST. SECOND."]
    assert mt.translate(["Title", "Tiêu đề"], ["en", "vi"], only="en") == ["TITLE", ""]


def test_bigram_restorer_uses_the_wording_of_the_kb():
    rs = BigramRestorer(["Máy giặt không vắt, báo lỗi.", "Bảo hành máy. Không chạy. Máy LG báo lỗi."])
    assert rs.restore("may giat LG ko vat, bao loi OE") == "máy giặt LG không vắt, báo lỗi OE"  # "báo" before "lỗi"
    assert rs.restore("máy giặt không vắt") is None and rs.restore("my washer is leaking water") is None
    rs = BigramRestorer(["Máy giặt cũ hiện để lâu."])
    assert rs.restore("may giat cu hien dE") == "máy giặt cũ hiện dE"  # a code, not "để"
    assert rs.restore("may giat cu hien de") == "máy giặt cũ hiện để"


def test_errors_and_gate_read_the_runs(setup):
    paths, kw = setup
    evaluate.evaluate(paths, "dev", experiment="exp", **kw)
    common = {"results": kw["results"], "root": kw["root"]}
    text = analysis.errors("exp", ["bm25", "hybrid"], depth=3, index_path=kw["index_path"], **common).read_text()
    assert "| q-dev-001 | vi+ | error_code | 1 | 0 |" in text and "| ok |" in text
    assert analysis.classify({"a": 60, "b": 40}, "a", "b", 50) == "too deep"
    assert analysis.classify({"a": 20, "b": 40}, "a", "b", 50) == "ranked low"
    assert analysis.classify({"a": None, "b": None}, "a", "b", 50) == "not retrieved"
    assert analysis.auroc(np.array([0.9, 0.8, 0.3, 0.1]), np.array([True, True, False, True])) == pytest.approx(2 / 3)
    assert "AUROC" in analysis.gate("exp", "hybrid", k=1, n=100, **common).read_text()
    signal = analysis.gate("exp", "hybrid", k=1, n=100, signal="exp/bm25", **common)
    assert signal.name.endswith("-signal-bm25.md") and "top score of exp/bm25" in signal.read_text()
    answers = kw["results"] / "answers.jsonl"  # the LLM abstains on every query: nothing is answered
    answers.write_text('{"query_id": "q-dev-001", "abstained": true}\n{"query_id": "q-dev-002", "abstained": true}\n')
    path = analysis.gate("exp", "hybrid", k=1, n=100, answers=answers, **common)
    text = path.read_text()
    assert path.name.endswith("-answers-answers.md")
    assert "LLM's abstention" in text and text.rstrip().endswith("| 0% | nan% | 0/0 | 2/2 |")


def test_generate_answers_from_the_run_and_counts_citations(setup, tmp_path, monkeypatch):
    paths, kw = setup
    evaluate.evaluate(paths, "dev", experiment="exp", **kw)
    monkeypatch.setenv("AMA_TEST_KEY", "secret")
    seen = []

    def transport(url, body, key):  # the first query cites passages 1 and 9, the second abstains
        seen.append(body["messages"])
        text = "Kiểm tra ống xả [1], rồi gọi thợ [9]." if len(seen) == 1 else f"{generate.NO_ANSWER} thiếu mã lỗi"
        return 200, {}, {"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}

    llm = LLM("m", key_name="AMA_TEST_KEY", cache=None, transport=transport)
    common = {"results": kw["results"], "root": kw["root"], "index_path": kw["index_path"], "llm": llm,
              "answers": tmp_path / "answers"}
    record = json.loads(generate.generate("exp", "bm25", "org/m", "vi", k=2, **common).read_text())
    assert record["counts"]["abstained"] == 1 and record["counts"]["invalid_citations"] == 1
    assert record["counts"]["citations"] == 1 and record["tokens"] == {"prompt_tokens": 10, "completion_tokens": 4}
    assert "[1] " in seen[0][1]["content"] and "[3] " not in seen[0][1]["content"] and "[NO_ANSWER]" in seen[0][0]["content"]
    rows = [json.loads(line) for line in (tmp_path / "answers/exp/bm25.org--m.vi-k2.dev.jsonl").read_text().splitlines()]
    assert rows[0]["cited"] == [1] and rows[1]["abstained"] and (tmp_path / "answers/exp/bm25.org--m.vi-k2.dev.sheet.tsv").exists()
    generate.generate("exp", "bm25", "org/m", "en", k=0, **common)  # LLM only: no passages, no citation rules
    assert "Passages" not in seen[-1][1]["content"] and "[NO_ANSWER]" not in seen[-1][0]["content"]


def test_write_summary_skips_records_that_are_not_runs(tmp_path):
    from pipeline.evaluate import write_summary
    (tmp_path / "x.gen.dev.json").write_text('{"tag": "x", "answers": 3}', encoding="utf-8")
    assert write_summary(tmp_path).read_text(encoding="utf-8").strip() == "tag"
