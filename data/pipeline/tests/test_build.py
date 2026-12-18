import copy
import hashlib

import numpy as np
import pytest

from pipeline.build import build
from pipeline.common import read_jsonl
from pipeline.search import Index
from pipeline.tests.conftest import CONFIG, fake_encoder


def files(path):
    return {f.relative_to(path).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(path.rglob("*")) if f.is_file() and f.name != "manifest.json"}


def test_rebuild_is_reproducible(kb_root, tmp_path):
    a = build(CONFIG, kb_root, tmp_path / "a", encoder=fake_encoder())
    b = build(CONFIG, kb_root, tmp_path / "b", encoder=fake_encoder())
    assert a.name == b.name and a.name.startswith("kb-") and files(a) == files(b)


def test_index_content_and_provenance(kb_root, tmp_path):
    path = build(CONFIG, kb_root, tmp_path, encoder=fake_encoder())
    chunks = read_jsonl(path / "chunks.jsonl")
    assert np.load(path / "embeddings.npy").shape == (len(chunks), 16)
    assert {c["document_id"] for c in chunks} == {"src:t-samsung-wm", "src:t-ifixit-wm", "card:washer:t-no-water"}
    card = next(c for c in chunks if c["document_id"].startswith("card:"))
    assert card["source_type"] == "curated_repair_card" and card["trust_level"] == "medium"  # draft card
    ifixit = next(c for c in chunks if c["document_id"] == "src:t-ifixit-wm")
    assert ifixit["brand_ids"] == [] and ifixit["model_ids"] == [] and ifixit["category_ids"] == ["washer"]

    index = Index(path)
    hit = index.search("lỗi 4C", "bm25", k=1)[0]
    assert hit["section_id"] == "src:t-samsung-wm#s0001" and hit["url"] == "https://example.com/samsung-wm"
    assert "| 4C | Không cấp nước |" in hit["text"]
    # B5: a source that lists other models does not match; a source with no model list does
    docs = {h["document_id"] for h in index.search("nước drain", "bm25", k=10, filters={"model_id": "samsung:other"})}
    assert "src:t-samsung-wm" not in docs and "src:t-ifixit-wm" in docs
    qv = fake_encoder()[0](["drain pump filter"])[0]
    assert index.search("", "dense", k=1, query_vector=qv)[0]["document_id"] == "src:t-ifixit-wm"


def test_versions_are_immutable(kb_root, tmp_path):
    build(CONFIG, kb_root, tmp_path, version="kb-test", encoder=fake_encoder())
    other = copy.deepcopy(CONFIG)
    other["chunking"]["strategy"] = "section"
    with pytest.raises(SystemExit):
        build(other, kb_root, tmp_path, version="kb-test", encoder=fake_encoder())


def test_add_context_prepends_the_llm_sentence():
    from pipeline.build import add_context

    class Fake:
        def chat(self, messages, **_):
            assert "<document>" in messages[0]["content"] and "Bước 1" in messages[0]["content"]
            return {"content": "  Đoạn này nói về lỗi 5C\nmáy giặt Samsung. "}

    meta = {"document_id": "d", "heading_path": ["Máy giặt", "5C"]}
    chunks = [{"document_id": "d", "text": "Máy giặt > 5C\nBước 1: vệ sinh lưới lọc"}]
    add_context(chunks, [(meta, "Bước 1: vệ sinh lưới lọc")], {"model": "x"}, llm=Fake())
    assert chunks[0]["text"] == "Đoạn này nói về lỗi 5C máy giặt Samsung.\nMáy giặt > 5C\nBước 1: vệ sinh lưới lọc"
