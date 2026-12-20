"""Dense retriever (AMA-65) against PostgreSQL + pgvector and the data pipeline's filter.

Needs a database with the `vector` extension: set KB_TEST_DATABASE_URL (e.g. the compose `db`
service), and numpy for `data/pipeline/lexical.allowed` (`uv sync --extra dense`). Skipped
otherwise, so the default test run stays offline.
The test writes one throwaway index version and deletes it.
"""

from __future__ import annotations

import itertools
import json
import math
import os
import random
import sys
import uuid

import pytest
from sqlalchemy import create_engine, text

from app.core.errors import ModuleUnavailable
from app.core.settings import REPO_ROOT
from app.modules.retrieval.dense import DenseRetriever
from app.modules.retrieval.interface import Filters

URL = os.environ.get("KB_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="set KB_TEST_DATABASE_URL to a PostgreSQL with pgvector")

DIM = 8
CATEGORIES, BRANDS, MODELS = ["washer", "fridge"], ["samsung", "lg"], ["samsung:a", "lg:b"]


def unit(rng: random.Random) -> list[float]:
    v = [rng.gauss(0, 1) for _ in range(DIM)]
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def corpus(rng: random.Random) -> list[dict]:
    """Every B5 case: shared or specific brands and models, several categories and source types."""
    chunks = []
    for s in range(15):
        for c in range(rng.randint(1, 3)):
            chunks.append(
                {
                    "chunk_id": f"s{s:02d}-c{c}",
                    "section_id": f"s{s:02d}",
                    "document_id": f"d{s % 4}",
                    "category_ids": rng.sample(CATEGORIES, rng.randint(1, 2)),
                    "brand_ids": rng.sample(BRANDS, rng.randint(0, 2)),
                    "model_ids": rng.sample(MODELS, rng.randint(0, 1)),
                    "source_type": rng.choice(["manual", "ifixit"]),
                    "embedding": unit(rng),
                }
            )
    return chunks


@pytest.fixture(scope="module")
def kb():
    pytest.importorskip("numpy")  # data/pipeline/lexical.py needs it
    sys.path.insert(0, str(REPO_ROOT / "data"))
    from pipeline.lexical import allowed

    engine = create_engine(URL)
    version, rng = f"kb-test-{uuid.uuid4().hex[:8]}", random.Random(0)
    chunks = corpus(rng)
    manifest = {
        "index_version": version,
        "embedding": {"model": "fake", "revision": "0", "dim": DIM},
        "config": {"dense": {"query_prefix": "query: "}},
    }
    with engine.begin() as conn:
        conn.exec_driver_sql((REPO_ROOT / "data" / "pipeline" / "kb_schema.sql").read_text(encoding="utf-8"))
        conn.execute(
            text("INSERT INTO kb.index_versions VALUES (:v, now(), CAST(:m AS jsonb), 'fake', :d, :n)"),
            {"v": version, "m": json.dumps(manifest), "d": DIM, "n": len(chunks)},
        )
        for d in sorted({c["document_id"] for c in chunks}):
            conn.execute(
                text(
                    "INSERT INTO kb.sources (index_version, source_id, source_type, trust_level, title, url)"
                    " VALUES (:v, :d, 'manual', 'official', :t, :u)"
                ),
                {"v": version, "d": d, "t": f"Title {d}", "u": f"https://example.com/{d}"},
            )
        for s in sorted({(c["section_id"], c["document_id"]) for c in chunks}):
            conn.execute(
                text(
                    "INSERT INTO kb.sections (index_version, section_id, document_id, ord, heading_path,"
                    " text, text_sha256) VALUES (:v, :s, :d, 0, :h, :x, '')"
                ),
                {"v": version, "s": s[0], "d": s[1], "h": [f"Title {s[1]}", s[0]], "x": f"text {s[0]}"},
            )
        for i, c in enumerate(chunks):
            conn.execute(
                text(
                    "INSERT INTO kb.chunks VALUES (:v, :id, :s, :d, 'table_rows', :o, 'x', :t, 'official',"
                    " 'vi', :cat, :brand, :model, CAST(:e AS vector), 'fake')"
                ),
                {
                    "v": version,
                    "id": c["chunk_id"],
                    "s": c["section_id"],
                    "d": c["document_id"],
                    "o": i,
                    "t": c["source_type"],
                    "cat": c["category_ids"],
                    "brand": c["brand_ids"],
                    "model": c["model_ids"],
                    "e": str(c["embedding"]),
                },
            )
    queries = {f"q{i}": unit(rng) for i in range(3)}
    seen = []

    def make_encoder(m: dict):
        seen.append(m)
        return lambda query: queries[query]

    yield DenseRetriever(engine, version, make_encoder), chunks, queries, allowed, seen
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM kb.index_versions WHERE index_version = :v"), {"v": version})


def expected(allowed, chunks, q, filters: dict, k: int) -> list[tuple[str, float]]:
    """What the data pipeline returns: allowed chunks, best chunk per section, by score then section id."""
    best: dict[str, float] = {}
    for c in chunks:
        if allowed(c, filters):
            score = sum(a * b for a, b in zip(c["embedding"], q, strict=True))
            best[c["section_id"]] = max(score, best.get(c["section_id"], -2.0))
    return sorted(best.items(), key=lambda x: (-x[1], x[0]))[:k]


def test_filters_and_ranking_match_the_data_pipeline(kb):
    retriever, chunks, queries, allowed, _ = kb
    grid = itertools.product(
        [None, *CATEGORIES],
        [None, *BRANDS],
        [None, "samsung:a"],
        [None, "samsung:washer:E1", "lg:fridge:E2"],
        [None, [], ["manual"]],
    )
    for (category, brand, model, code, types), (name, q) in itertools.product(grid, queries.items()):
        f = {
            "category_id": category,
            "brand_id": brand,
            "model_id": model,
            "error_code_id": code,
            "source_types": types,
        }
        want = expected(allowed, chunks, q, f, k=5)
        got = retriever.search(name, Filters(**f), k=5)
        assert [s.section_id for s in got] == [sid for sid, _ in want], f
        assert all(math.isclose(s.score, w, abs_tol=1e-5) for s, (_, w) in zip(got, want, strict=True)), f


def test_sections_carry_rank_provenance_and_stage_score(kb):
    retriever, _, _, _, seen = kb
    got = retriever.search("q0", Filters(), k=4)
    assert [s.rank for s in got] == [1, 2, 3, 4]
    assert all(s.stage_scores == {"dense": s.score} for s in got)
    assert got[0].url.startswith("https://example.com/d") and got[0].heading_path[1] == got[0].section_id
    assert seen[0]["config"]["dense"]["query_prefix"] == "query: "  # the encoder is built from the manifest


def test_missing_index_version_is_unavailable_not_a_crash():
    with pytest.raises(ModuleUnavailable):
        DenseRetriever(create_engine(URL), "kb-does-not-exist", lambda m: lambda q: [])
