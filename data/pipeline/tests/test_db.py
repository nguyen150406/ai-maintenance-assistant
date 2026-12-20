"""Integration test against PostgreSQL + pgvector. Runs only when AMA_TEST_DATABASE_URL is set, e.g.
docker run --rm -d -p 55432:5432 -e POSTGRES_USER=ama -e POSTGRES_PASSWORD=ama pgvector/pgvector:pg16
AMA_TEST_DATABASE_URL=postgresql://ama:ama@localhost:55432/ama uv run pytest pipeline/tests/test_db.py
"""
import os

import pytest

from pipeline.build import build
from pipeline.db import dense_search, load
from pipeline.tests.conftest import CONFIG, fake_encoder

DSN = os.environ.get("AMA_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DSN, reason="AMA_TEST_DATABASE_URL not set")


def test_load_and_dense_query(kb_root, tmp_path):
    path = build(CONFIG, kb_root, tmp_path, version="kb-pytest", encoder=fake_encoder())
    first = load(path, DSN)
    assert load(path, DSN) == first  # reloading a version replaces its rows
    assert first["chunks"] == first["vectors"] > 0 and first["sources"] == 3
    qv = fake_encoder()[0](["drain pump filter"])[0]
    top = dense_search(DSN, "kb-pytest", qv, k=1, category="washer")[0]
    assert top["section_id"] == "src:t-ifixit-wm#s0001" and top["url"] == "https://example.com/ifixit-wm"
    rows = dense_search(DSN, "kb-pytest", qv, k=5, category="washer", model="samsung:other")
    assert rows and not any(r["section_id"].startswith("src:t-samsung") for r in rows)  # B5 model rule in SQL
