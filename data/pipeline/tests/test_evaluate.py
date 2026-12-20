import json
import math

import numpy as np
import pytest
import yaml

from pipeline import evaluate
from pipeline.build import build
from pipeline.models import Embedder, Reranker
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
    deep = evaluate.query_metrics([f"n{i}" for i in range(14)] + ["a"], {"a": 1})  # relevant at rank 15
    assert (deep["recall@10"], deep["recall@20"], deep["recall@100"]) == (0.0, 1.0, 1.0)
    none = evaluate.query_metrics(["a"], {"a": 0})  # no relevant section: left out of the means
    assert none["ndcg@10"] is None and none["judged@10"] == pytest.approx(0.1)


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
