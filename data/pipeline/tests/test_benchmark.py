import json

import pytest

from pipeline import benchmark
from pipeline.build import build
from pipeline.search import Index
from pipeline.tests.conftest import CONFIG, fake_encoder

QUERIES = [
    {"query_id": "q-dev-001", "text": "máy giặt samsung báo 4C", "language": "vi", "query_type": "error_code",
     "category_id": "washer", "brand_id": "samsung", "error_code_id": "samsung:washer:4C"},
    {"query_id": "q-dev-002", "text": "washer won't drain water", "language": "en", "query_type": "ambiguous",
     "category_id": "washer", "hidden_facts": {"brand_id": "samsung"}},
]


@pytest.fixture
def bench(kb_root, tmp_path):
    root = tmp_path / "bench"
    root.mkdir()
    (root / "dev.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in QUERIES), encoding="utf-8")
    return root, build(CONFIG, kb_root, tmp_path / "idx", encoder=fake_encoder())


def answers(*keys):
    it = iter(keys)
    return lambda prompt: next(it)


def encode(text):
    return fake_encoder()[0]([text])[0]


def test_leakage_ignores_diacritics(bench):
    _, path = bench
    copied = {**QUERIES[1], "text": "my washer: clogged drain pump filter stops the water"}
    unaccented = {**QUERIES[0], "query_id": "q-dev-003", "text": "do giat don mot phia lam may khong vat"}
    assert [x.split(":")[0] for x in benchmark.leaks([copied, unaccented, QUERIES[0]], Index(path))] == \
        ["q-dev-002", "q-dev-003"]


def test_leakage_covers_headings_and_symptom_words(bench):
    _, path = bench
    qs = [{"query_id": "q-dev-004", "text": "nhà mình máy giặt không cấp nước"},  # card title in the heading path
          {"query_id": "q-dev-005", "text": "tivi màn hình đen nhưng vẫn nghe tiếng"}]  # vocab symptom synonym
    assert [x.split(" also in ")[1] for x in benchmark.leaks(qs, Index(path))] == \
        ["card:washer:t-no-water#s0001", "television.sound_no_picture"]


def test_pool_judge_qrels(bench, capsys):
    root, path = bench
    pool = benchmark.pool("dev", path, root, encode)
    pairs = [line.split("\t")[:2] for line in pool.read_text().splitlines() if line.startswith("q-")]
    assert pairs and {q for q, _ in pairs} == {"q-dev-001", "q-dev-002"}
    assert "# run hybrid-rrf60-official" in pool.read_text() and len(set(map(tuple, pairs))) == len(pairs)
    assert benchmark.pool("dev", path, root, encode).read_text() == pool.read_text()  # incremental, idempotent

    n = len(pairs)
    benchmark.judge("dev", "M1", index_path=path, root=root, ask=answers("?", "2", *["1"] * (n - 1)))
    benchmark.judge("dev", "M2", index_path=path, root=root, ask=answers("0", *["1"] * (n - 2), "q"))
    benchmark.qrels("dev", root)
    out = capsys.readouterr().out
    assert "kappa M1-M2" in out and "1 disagreements wait" in out
    assert "hidden_facts (judge against these): brand_id=samsung" in out
    first = tuple(pairs[0])
    assert f"{first[0]} 0 {first[1]} 0\n" in (root / "qrels" / "dev.qrels").read_text()  # lower grade until adjudicated

    benchmark.judge("dev", "M3", adjudicate=True, index_path=path, root=root, ask=answers("2"))
    benchmark.qrels("dev", root)
    assert f"{first[0]} 0 {first[1]} 2\n" in (root / "qrels" / "dev.qrels").read_text()
    assert "disagreements wait" not in capsys.readouterr().out


def test_llm_labels_fill_dev_qrels(bench, capsys):
    root, path = bench
    pool = benchmark.pool("dev", path, root, encode)
    pairs = [tuple(line.split("\t")[:2]) for line in pool.read_text().splitlines() if line.startswith("q-")]
    (root / "judgments").mkdir()
    (root / "judgments" / "dev.claude.tsv").write_text(
        "query_id\tsection_id\tgrade\tannotator\tjudged_at\tnote\n"
        + "".join(f"{q}\t{s}\t2\tclaude\t-\tlý do {i}\n" for i, (q, s) in enumerate(pairs[:2])), encoding="utf-8")
    benchmark.qrels("dev", root)
    assert (root / "qrels" / "dev.qrels").read_text() == "".join(f"{q} 0 {s} 2\n" for q, s in sorted(pairs[:2]))
    assert "2 judgments (2 LLM labels)" in capsys.readouterr().out
    benchmark.judge("dev", "M1", index_path=path, root=root, ask=answers("", "0"), review="claude")
    assert "claude: 2  lý do 0" in capsys.readouterr().out
    assert benchmark.read_judgments("dev", root)["M1"] == {pairs[0]: 2, pairs[1]: 0}  # Enter keeps, a key replaces
    benchmark.qrels("dev", root)
    assert "kappa M1-claude on 2 pairs" in capsys.readouterr().out
    assert f"{pairs[1][0]} 0 {pairs[1][1]} 0\n" in (root / "qrels" / "dev.qrels").read_text()  # the member's grade wins
    assert not benchmark.conflicts(benchmark.read_judgments("dev", root))  # the LLM never needs adjudication
    for name in ("pools/test.tsv", "judgments/test.claude.tsv"):
        (root / name).write_text((root / name.replace("test", "dev", 1)).read_text(), encoding="utf-8")
    benchmark.qrels("test", root)
    assert (root / "qrels" / "test.qrels").read_text() == ""  # test qrels never use LLM labels


def test_variants_keep_slots_and_qrels(bench):
    root, _ = bench
    assert benchmark.nodiac("Điều hoà Daikin báo lỗi U4") == "Dieu hoa Daikin bao loi U4"
    benchmark.variants("dev", root)
    (nd,) = benchmark.queries("dev", root, "nodiac")  # only the query typed with diacritics gets one
    assert (nd["query_id"], nd["text"], nd["variant"]) == ("q-dev-001", "may giat samsung bao 4C", "nodiac")
    assert nd["error_code_id"] == "samsung:washer:4C"


def test_pool_adds_run_files(bench):
    root, path = bench
    sid = next(iter(Index(path).sections))
    run = root / "cand-x-kb-2026-01-01-abcdef.run"
    run.write_text(f"q-dev-002 Q0 {sid} 1 3.5 cand-x\n")
    out = benchmark.pool("dev", path, root, encode, run_files=(str(run),))  # the CLI passes strings
    assert out == root / "pools" / "dev.tsv"
    assert run.read_text() == f"q-dev-002 Q0 {sid} 1 3.5 cand-x\n"  # the run file is input only
    text = out.read_text()
    assert "# run cand-x kb-2026-01-01-abcdef depth 10" in text
    assert any(line.startswith(f"q-dev-002\t{sid}\t") and "cand-x@1" in line for line in text.splitlines())
    bad = root / "y-kb-2026-01-01-abcdef.run"
    bad.write_text(f"q-dev-999 Q0 {sid} 1 1.0 y\n")
    with pytest.raises(SystemExit, match="not in dev"):
        benchmark.pool("dev", path, root, encode, run_files=(bad,))
