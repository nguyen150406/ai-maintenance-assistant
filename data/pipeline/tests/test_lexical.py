import bm25s
import numpy as np
import pytest

from pipeline.build import build
from pipeline.lexical import allowed
from pipeline.search import Index
from pipeline.tests.conftest import CONFIG, fake_encoder

SAMSUNG = {"category_ids": ["washer"], "brand_ids": ["samsung"], "model_ids": ["samsung:wa10j5710sg"],
           "source_type": "official_support_article"}
IFIXIT = {"category_ids": ["washer"], "brand_ids": [], "model_ids": [], "source_type": "ifixit_guide"}


def test_filters():
    assert allowed(SAMSUNG, None) and allowed(SAMSUNG, {"model_id": None, "source_types": []})
    assert not allowed(SAMSUNG, {"model_id": "samsung:other"}) and allowed(IFIXIT, {"model_id": "samsung:other"})
    assert not allowed(SAMSUNG, {"brand_id": "lg"}) and allowed(IFIXIT, {"brand_id": "lg"})
    assert not allowed(IFIXIT, {"category_id": "fridge"})
    # an error code implies its brand and category; a contradicting brand matches nothing
    assert allowed(SAMSUNG, {"error_code_id": "samsung:washer:4C"})
    assert not allowed(SAMSUNG, {"error_code_id": "lg:washer:OE"}) and allowed(IFIXIT, {"error_code_id": "lg:washer:OE"})
    assert not allowed(IFIXIT, {"error_code_id": "samsung:fridge:22E"})
    assert not allowed(IFIXIT, {"error_code_id": "samsung:washer:4C", "brand_id": "lg"})
    assert allowed(SAMSUNG, {"source_types": ["official_support_article"]})
    assert not allowed(IFIXIT, {"source_types": ["official_support_article"]})
    with pytest.raises(ValueError):
        allowed(SAMSUNG, {"model": "samsung:other"})


@pytest.fixture
def index(kb_root, tmp_path):
    return Index(build(CONFIG, kb_root, tmp_path, encoder=fake_encoder()))


def test_default_bm25_equals_the_stored_index(index):
    stored = bm25s.BM25.load(str(index.path / "bm25"))
    lexical = index.lexical("bm25")
    query = "lỗi 4C không cấp nước"
    ids = [lexical.vocab[t] for t in lexical.analyze(query) if t in lexical.vocab]
    assert np.allclose(stored.get_scores(ids), lexical.scores(query))


def test_modes_parameters_and_contract_shape(index):
    for mode in ("bm25", "tfidf"):
        hit = index.search("lỗi 4C", mode, k=1)[0]
        assert hit["section_id"] == "src:t-samsung-wm#s0001" and list(hit["stage_scores"]) == ["lexical"]
        assert set(hit) == {"section_id", "document_id", "rank", "score", "stage_scores", "title", "heading_path",
                            "page", "url", "source_type", "trust_level", "text"}
    assert index.search("zzz qqq", "bm25") == [] == index.search("", "tfidf")
    a, b = index.scores("drain filter", "bm25"), index.scores("drain filter", "bm25", k1=0.9, b=0.4)
    assert not np.allclose(a, b) and (a > 0).sum() == (b > 0).sum()
    assert index.search("khong cap nuoc", "bm25") == []  # v1 needs the diacritics, +fold does not
    assert index.search("khong cap nuoc", "bm25", analyzer="syllable+fold", k=1)
    official = index.search("nước", "bm25", k=10, filters={"source_types": ["official_support_article"]})
    assert official and {h["source_type"] for h in official} == {"official_support_article"}
