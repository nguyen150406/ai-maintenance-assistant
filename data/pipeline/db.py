"""AMA-39: load an index version into the PostgreSQL kb schema (data-knowledge-base.md B4).

Reloading a version replaces its rows in one transaction; other versions are untouched.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from .common import INDEXES, read_jsonl

SCHEMA = Path(__file__).with_name("kb_schema.sql")
DEFAULT_DSN = "postgresql://ama:ama@localhost:5432/ama"  # infra/.env.example (AMA-31)
VOCAB_KEYS = {"categories": "category_id", "brands": "brand_id", "models": "model_id", "symptoms": "symptom_id",
              "error_codes": "error_code_id"}


def dsn() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_DSN).replace("postgresql+psycopg://", "postgresql://")


def load(path: Path, conninfo: str) -> dict:
    import psycopg
    from pgvector.psycopg import register_vector
    from psycopg.types.json import Jsonb

    m = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    v = m["index_version"]
    chunks, sections = read_jsonl(path / "chunks.jsonl"), read_jsonl(path / "sections.jsonl")
    sources, cards = read_jsonl(path / "sources.jsonl"), read_jsonl(path / "cards.jsonl")
    vectors = np.load(path / "embeddings.npy") if (path / "embeddings.npy").exists() else None
    emb_model = (m["embedding"] or {}).get("model")
    with psycopg.connect(conninfo) as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM kb.chunks WHERE index_version = %s", (v,))
            cur.execute("DELETE FROM kb.sections WHERE index_version = %s", (v,))
            cur.execute("DELETE FROM kb.index_versions WHERE index_version = %s", (v,))
            cur.execute("INSERT INTO kb.index_versions VALUES (%s, %s, %s, %s, %s, %s)",
                        (v, m["created_at"], Jsonb(m), emb_model, (m["embedding"] or {}).get("dim"), len(chunks)))
            cur.executemany(
                "INSERT INTO kb.sources VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                [(v, s["source_id"], s["source_type"], s["trust_level"], s["title"], s.get("publisher"), s.get("url"),
                  s.get("language"), s["category_ids"], s["brand_ids"], s["model_ids"], s.get("licence"),
                  s.get("retrieved_at"), s.get("version"), s.get("sha256")) for s in sources])
            cur.executemany(
                "INSERT INTO kb.sections VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                [(v, s["section_id"], s["document_id"], s["order"], s["heading_path"], s["section_type"],
                  s.get("page_start"), s.get("page_end"), s["language"], s["text"], s["text_sha256"])
                 for s in sections])
            cur.executemany(
                "INSERT INTO kb.chunks VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                [(v, c["chunk_id"], c["section_id"], c["document_id"], c["strategy"], c["order"], c["text"],
                  c["source_type"], c["trust_level"], c["language"], c["category_ids"], c["brand_ids"],
                  c["model_ids"], vectors[i] if vectors is not None else None, emb_model)
                 for i, c in enumerate(chunks)])
            cur.executemany("INSERT INTO kb.vocab VALUES (%s,%s,%s,%s)",
                            [(v, kind, r[key], Jsonb(r)) for kind, key in VOCAB_KEYS.items()
                             for r in read_jsonl(path / "vocab" / f"{kind}.jsonl")])
            cur.executemany("INSERT INTO kb.cards VALUES (%s,%s,%s)", [(v, c["card_id"], Jsonb(c)) for c in cards])
            cur.execute("SELECT (SELECT count(*) FROM kb.sources WHERE index_version = %(v)s),"
                        " (SELECT count(*) FROM kb.sections WHERE index_version = %(v)s),"
                        " (SELECT count(*) FROM kb.chunks WHERE index_version = %(v)s),"
                        " (SELECT count(*) FROM kb.chunks WHERE index_version = %(v)s AND embedding IS NOT NULL)",
                        {"v": v})
            counts = dict(zip(("sources", "sections", "chunks", "vectors"), cur.fetchone()))
    return {"index_version": v, **counts}


DENSE_SQL = """
SELECT c.chunk_id, c.section_id, 1 - (c.embedding <=> %(q)s) AS score, s.heading_path, s.page_start,
       src.title, src.url, src.source_type, src.trust_level
FROM kb.chunks c
JOIN kb.sections s USING (index_version, section_id)
JOIN kb.sources src ON src.index_version = c.index_version AND src.source_id = c.document_id
WHERE c.index_version = %(v)s
  AND (%(cat)s::text IS NULL OR %(cat)s = ANY (c.category_ids))
  AND (%(brand)s::text IS NULL OR c.brand_ids = '{}' OR %(brand)s = ANY (c.brand_ids))
  AND (%(model)s::text IS NULL OR c.model_ids = '{}' OR %(model)s = ANY (c.model_ids))
ORDER BY c.embedding <=> %(q)s
LIMIT %(k)s
"""


def dense_search(conninfo: str, version: str, vector: np.ndarray, k: int = 5, category=None, brand=None, model=None):
    """Exact cosine search with the B5 filter, joined back to section and source (provenance)."""
    import psycopg
    from pgvector.psycopg import register_vector
    from psycopg.rows import dict_row

    with psycopg.connect(conninfo, row_factory=dict_row) as conn:
        register_vector(conn)
        return conn.execute(DENSE_SQL, {"q": vector, "v": version, "cat": category, "brand": brand,
                                        "model": model, "k": k}).fetchall()


def run(version: str | None) -> int:
    from .search import latest

    path = INDEXES / version if version else latest()
    print(load(path, dsn()))
    return 0
