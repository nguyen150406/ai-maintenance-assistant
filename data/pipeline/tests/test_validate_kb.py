import csv
import json

import pytest

from pipeline.build import build
from pipeline.tests.conftest import CONFIG, fake_encoder
from pipeline.validate_kb import check


def edit_registry(root, source_id, **changes):
    path = root / "registry" / "sources.csv"
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cols, rows = reader.fieldnames, list(reader)
    for r in rows:
        if r["source_id"] == source_id:
            r.update(changes)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def edit_jsonl(path, fn):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    path.write_text("".join(json.dumps(fn(r), ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def test_clean_root_has_no_errors(kb_root):
    build(CONFIG, kb_root, kb_root / "indexes", encoder=fake_encoder())
    errors, warnings = check(kb_root)
    assert errors == [] and warnings == []


BREAKS = {
    "unattributed raw file": (lambda r: (r / "raw" / "stray.pdf").write_bytes(b"%PDF"), "no registry row"),
    "raw file changed": (lambda r: (r / "raw" / "t-ifixit-wm.html").write_text("changed"), "sha256 differs"),
    "raw file missing": (lambda r: (r / "raw" / "t-ifixit-wm.html").unlink(), "no raw file"),
    "excluded without reason": (lambda r: edit_registry(r, "src:t-video", excluded_reason=""), "without excluded_reason"),
    "missing metadata": (lambda r: edit_registry(r, "src:t-ifixit-wm", licence=""), "licence is empty"),
    "model of another brand": (lambda r: edit_registry(r, "src:t-ifixit-wm", model_ids="samsung:wa10j5710sg"),
                               "does not belong"),
    "orphan section": (lambda r: edit_registry(r, "src:t-ifixit-wm", status="excluded", excluded_reason="x"),
                       "orphan section"),
    "ingested without sections": (lambda r: (r / "sections" / "t-ifixit-wm.jsonl").unlink(), "has no sections"),
    "section text changed": (lambda r: edit_jsonl(r / "processed" / "sections" / "t-ifixit-wm.jsonl",
                                                  lambda x: {**x, "text": x["text"] + "!"}), "text_sha256"),
    "section IDs out of order": (lambda r: edit_jsonl(r / "sections" / "t-samsung-wm.jsonl",
                                                      lambda x: {**x, "order": x["order"] + 1}), "in order"),
}


@pytest.mark.parametrize("name", BREAKS)
def test_broken_fixture_is_detected(kb_root, name):
    breaker, message = BREAKS[name]
    breaker(kb_root)
    errors, _ = check(kb_root)
    assert any(message in e for e in errors), errors


@pytest.mark.parametrize("name,breaker,message", [
    ("orphan chunk", lambda p: edit_jsonl(p / "chunks.jsonl", lambda c: {**c, "section_id": "src:t-ifixit-wm#s0099"}),
     "orphan chunk"),
    ("metadata drift", lambda p: edit_jsonl(p / "chunks.jsonl", lambda c: {**c, "trust_level": "high"}),
     "metadata differs"),
    ("missing embeddings", lambda p: (p / "embeddings.npy").unlink(), "embeddings.npy is missing"),
    ("chunk dropped", lambda p: (p / "chunks.jsonl").write_text(
        "".join((p / "chunks.jsonl").read_text(encoding="utf-8").splitlines(True)[:-1]), encoding="utf-8"),
     "manifest says"),
])
def test_broken_index_is_detected(kb_root, name, breaker, message):
    path = build(CONFIG, kb_root, kb_root / "indexes", encoder=fake_encoder())
    breaker(path)
    errors, _ = check(kb_root, path.name)
    assert any(message in e for e in errors), errors


def test_frozen_test_split_cannot_change(kb_root):
    from pipeline.validate_kb import freeze_benchmark

    test = kb_root / "benchmark" / "diagnosis" / "test.jsonl"
    test.parent.mkdir(parents=True)
    test.write_text('{"case_id": "case:washer:0001"}\n', encoding="utf-8")
    assert freeze_benchmark(kb_root) == ["diagnosis/test.jsonl"] and check(kb_root)[0] == []
    test.write_text('{"case_id": "case:washer:0002"}\n', encoding="utf-8")
    assert any("frozen test split changed" in e for e in check(kb_root)[0])
