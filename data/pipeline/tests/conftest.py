"""A tiny KB root (registry, vocab, sections, section text, one card) for build, search, db and validate tests."""
import csv
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

DATA = Path(__file__).resolve().parents[2]
COLUMNS = ["source_id", "source_type", "trust_level", "title", "publisher", "url", "language", "brand_ids",
           "category_ids", "model_ids", "licence", "retrieved_at", "version", "sha256", "status", "excluded_reason",
           "notes"]
SOURCES = [
    {"source_id": "src:t-samsung-wm", "source_type": "official_support_article", "trust_level": "high",
     "title": "Mã lỗi máy giặt", "publisher": "Samsung VN", "url": "https://example.com/samsung-wm", "language": "vi",
     "brand_ids": "samsung", "category_ids": "washer", "model_ids": "samsung:wa10j5710sg", "licence": "copyright",
     "retrieved_at": "2026-12-06", "status": "ingested"},
    {"source_id": "src:t-ifixit-wm", "source_type": "ifixit_guide", "trust_level": "medium", "title": "Washer won't drain",
     "publisher": "iFixit", "url": "https://example.com/ifixit-wm", "language": "en", "category_ids": "washer",
     "licence": "CC BY-NC-SA 3.0", "retrieved_at": "2026-12-06", "status": "ingested"},
    {"source_id": "src:t-video", "source_type": "official_support_article", "trust_level": "high", "title": "Video",
     "publisher": "Samsung VN", "url": "https://example.com/video", "language": "vi", "brand_ids": "samsung",
     "category_ids": "washer", "licence": "copyright", "status": "excluded", "excluded_reason": "video-only page"},
]
SECTIONS = {
    "t-samsung-wm": [
        (["Mã lỗi máy giặt", "Bảng mã lỗi"], "error_code_table",
         "| Mã | Ý nghĩa | Cách xử lý |\n| 4C | Không cấp nước | Mở van nước, vệ sinh lưới lọc |\n"
         "| 5C | Không xả nước | Vệ sinh bộ lọc xả |"),
        (["Mã lỗi máy giặt", "Máy không vắt"], "troubleshooting", "Đồ giặt dồn một phía làm máy không vắt. Trải đều đồ."),
    ],
    "t-ifixit-wm": [
        (["Washer won't drain", "Clogged drain pump"], "troubleshooting",
         "A clogged drain pump filter stops the water from draining. Clean the filter."),
    ],
}
CARD = {
    "card_id": "card:washer:t-no-water", "version": 1, "status": "draft", "category_id": "washer",
    "applies_to": {"brand_ids": ["samsung"], "model_ids": []}, "trigger": {"symptom_ids": ["washer.no_fill"]},
    "title": {"vi": "Máy giặt không cấp nước"},
    "causes": [{"cause_id": "valve_closed", "section_id": "card:washer:t-no-water#s0001",
                "title": {"vi": "Van nước bị khóa"}, "likelihood": "common",
                "steps": [{"order": 1, "actor": "user", "instruction": {"vi": "Mở van nước cấp."},
                           "safety_level": "safe"}],
                "evidence": [{"document_id": "src:t-samsung-wm", "section_id": "src:t-samsung-wm#s0001"}]}],
    "authors": ["M1"], "updated": "2026-12-06",
}


def make_root(root: Path) -> Path:
    shutil.copytree(DATA / "vocab", root / "vocab")
    (root / "registry").mkdir()
    (root / "raw").mkdir()
    for s in SOURCES:
        if s["status"] == "ingested":
            raw = root / "raw" / (s["source_id"].split(":")[1] + ".html")
            raw.write_text(f"<html>{s['title']}</html>", encoding="utf-8")
            s["sha256"] = hashlib.sha256(raw.read_bytes()).hexdigest()
    with (root / "registry" / "sources.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(SOURCES)
    for slug, secs in SECTIONS.items():
        meta, texts = [], []
        for n, (path, kind, text) in enumerate(secs, 1):
            sid = f"src:{slug}#s{n:04d}"
            meta.append({"section_id": sid, "document_id": f"src:{slug}", "order": n, "heading_path": path,
                         "section_type": kind, "language": "en" if "ifixit" in slug else "vi",
                         "char_count": len(text), "text_sha256": hashlib.sha256(text.encode()).hexdigest()})
            texts.append({"section_id": sid, "text": text})
        for folder, rows in (("sections", meta), ("processed/sections", texts)):
            (root / folder).mkdir(parents=True, exist_ok=True)
            (root / folder / f"{slug}.jsonl").write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (root / "cards").mkdir()
    (root / "cards" / "t_no_water.json").write_text(json.dumps(CARD, ensure_ascii=False), encoding="utf-8")
    return root


def fake_encoder():
    """Deterministic 16-d bag-of-words vectors: lets tests run without downloading a model."""
    def encode(texts):
        out = np.zeros((len(texts), 16), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in t.lower().split():
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % 16] += 1
        return out / np.linalg.norm(out, axis=1, keepdims=True)
    return encode, "test"


CONFIG = {"chunking": {"strategy": "table_rows", "max_chars": 1200}, "lexical": {"k1": 1.5, "b": 0.75},
          "dense": {"enabled": True, "model": "fake-16d", "query_prefix": "", "passage_prefix": ""}}


@pytest.fixture
def kb_root(tmp_path):
    return make_root(tmp_path / "kb")
