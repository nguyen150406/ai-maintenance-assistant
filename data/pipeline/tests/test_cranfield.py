import numpy as np
import pytest

from pipeline import cranfield


def test_load_numbers_queries_by_order_and_reads_minus_one_as_the_source_document(tmp_path):
    (tmp_path / "cran.all.1400").write_text(
        ".I 1\n.T\nwing flow .\n.A\nx\n.B\ny\n.W\nwing flow .\n  lift of a wing .\n.I 2\n.T\nheat .\n.W\nheat transfer .\n",
        encoding="latin-1")
    (tmp_path / "cran.qry").write_text(".I 001\n.W\nlift of wings .\n.I 004\n.W\nheat .\n", encoding="latin-1")
    (tmp_path / "cranqrel").write_text("1 1 1\n1 2 -1\n2 2 4\n", encoding="latin-1")
    docs, queries, qrels, sources = cranfield.load(tmp_path)
    assert docs == {"1": "wing flow . lift of a wing .", "2": "heat transfer ."}
    assert queries == {"1": "lift of wings .", "2": "heat ."}  # qrels count queries 1, 2, ... not by .I label
    assert qrels == {"1": {"1": 4}, "2": {"2": 1}}  # gain 5 - code
    assert sources == {"1": "2"}


def test_source_document_leaves_the_ranking_before_the_cut():
    scores = np.array([0.1, 0.9, 0.5, 0.3])
    assert cranfield.ranking(scores, ["a", "b", "c", "d"], depth=2) == ["b", "c"]
    assert cranfield.ranking(scores, ["a", "b", "c", "d"], skip="b", depth=2) == ["c", "d"]  # still 2 documents
    assert cranfield.ranking(scores, ["a", "b", "c", "d"], skip="a", depth=2) == ["b", "c"]


def test_term_choices():
    assert cranfield.make_analyzer("words+stop")("The lift of the wings") == ["lift", "wings"]
    pytest.importorskip("Stemmer")
    assert cranfield.make_analyzer("words+stop+stem")("The lift of the wings") == ["lift", "wing"]


def test_interpolated_precision_and_rrf():
    # relevant at ranks 1 and 3 of 2 relevant: P = 1 up to recall 0.5, then 2/3
    assert cranfield.interpolated(["a", "x", "b"], {"a", "b"}) == [1.0] * 6 + [2 / 3] * 5
    assert cranfield.rrf(["a", "b"], ["b", "c"]) == ["b", "a", "c"]
