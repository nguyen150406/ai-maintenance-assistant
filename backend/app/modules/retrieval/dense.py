"""Dense first stage (AMA-65): bi-encoder query embedding and exact vector search over kb.chunks (pgvector).

The KB side writes the kb schema (`pipeline build`, then `pipeline load-db`); this module only reads
it. The model, revision and query prefix come from the manifest of the loaded index version, so a
query is always encoded the way its passages were. Scores are inner products of normalised vectors
(cosine), as in the eval harness. A section scores as its best chunk (MaxP), and the filters follow
`data/pipeline/lexical.allowed` (data-knowledge-base.md B5): app/tests/test_dense.py checks both
against the data pipeline.

A failure raises ModuleUnavailable("dense"); the retrieval facade reports it as `dense_unavailable`
and goes on lexical-only (system-design.md §7).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import ModuleUnavailable
from app.modules.retrieval.interface import Filters, RetrievedSection

Encoder = Callable[[str], Sequence[float]]  # query text, prefix included -> normalised vector

LATEST = text("SELECT index_version FROM kb.index_versions ORDER BY created_at DESC LIMIT 1")
MANIFEST = text("SELECT manifest FROM kb.index_versions WHERE index_version = :v")
# ponytail: exact scan (kb_schema.sql has no HNSW index); fine for a few thousand chunks, add HNSW past ~100k.
SEARCH = text("""
WITH best AS (
    SELECT section_id, max(-(embedding <#> CAST(:q AS vector))) AS score
    FROM kb.chunks
    WHERE index_version = :v AND embedding IS NOT NULL
      AND (CAST(:category AS text) IS NULL OR CAST(:category AS text) = ANY (category_ids))
      AND (CAST(:brand AS text) IS NULL OR brand_ids = '{}' OR CAST(:brand AS text) = ANY (brand_ids))
      AND (CAST(:model AS text) IS NULL OR model_ids = '{}' OR CAST(:model AS text) = ANY (model_ids))
      AND (CAST(:types AS text[]) IS NULL OR source_type = ANY (CAST(:types AS text[])))
    GROUP BY section_id
    ORDER BY score DESC, section_id
    LIMIT :k
)
SELECT b.section_id, b.score, s.document_id, s.heading_path, s.page_start, s.text,
       src.title, src.url, src.source_type, src.trust_level
FROM best b
JOIN kb.sections s ON s.index_version = :v AND s.section_id = b.section_id
JOIN kb.sources src ON src.index_version = :v AND src.source_id = s.document_id
ORDER BY b.score DESC, b.section_id
""")


def sql_filters(filters: Filters) -> dict | None:
    """B5 as SQL parameters; None when the filters contradict each other (no chunk can match).

    An error code "<brand>:<category>:<code>" implies its brand and category; an empty brand or
    model list on a chunk means it covers all brands or models."""
    category, brand = filters.category_id, filters.brand_id
    if filters.error_code_id:
        code_brand, code_category, _ = filters.error_code_id.split(":", 2)
        if (brand and brand != code_brand) or (category and category != code_category):
            return None
        brand, category = code_brand, code_category
    return {
        "category": category or None,
        "brand": brand or None,
        "model": filters.model_id or None,
        "types": filters.source_types or None,
    }


def sentence_transformer(manifest: dict) -> Encoder:
    """The query encoder the index version was built with (needs the `dense` extra)."""
    from sentence_transformers import SentenceTransformer

    emb, prefix = manifest["embedding"], manifest["config"]["dense"]["query_prefix"]
    model = SentenceTransformer(emb["model"], revision=emb["revision"], device="cpu")
    return lambda query: model.encode(prefix + query, normalize_embeddings=True).tolist()


class DenseRetriever:
    def __init__(
        self,
        engine: Engine,
        index_version: str | None = None,
        make_encoder: Callable[[dict], Encoder] = sentence_transformer,
    ):
        try:
            with engine.connect() as conn:
                self.index_version = index_version or conn.execute(LATEST).scalar_one()
                manifest = conn.execute(MANIFEST, {"v": self.index_version}).scalar_one()
        except SQLAlchemyError as e:
            raise ModuleUnavailable("dense", f"no kb index version {index_version or ''} loaded: {e}") from e
        if not manifest.get("embedding"):
            raise ModuleUnavailable("dense", f"{self.index_version} was built without embeddings")
        self.engine, self.model = engine, manifest["embedding"]["model"]
        try:
            self.encode = make_encoder(manifest)
        except Exception as e:  # `dense` extra not installed, model download or load error
            raise ModuleUnavailable("dense", f"query encoder: {e!r}") from e

    def search(self, query: str, filters: Filters, k: int = 100) -> list[RetrievedSection]:
        params = sql_filters(filters)
        if params is None:
            return []
        try:
            embedding = self.encode(query)
        except Exception as e:
            raise ModuleUnavailable("dense", f"query encoder: {e!r}") from e
        vector = "[" + ",".join(repr(float(x)) for x in embedding) + "]"
        try:
            with self.engine.connect() as conn:
                rows = conn.execute(
                    SEARCH, {**params, "q": vector, "v": self.index_version, "k": k}
                ).mappings()
                rows = list(rows)
        except SQLAlchemyError as e:
            raise ModuleUnavailable("dense", str(e)) from e
        return [
            RetrievedSection(
                section_id=r["section_id"],
                document_id=r["document_id"],
                rank=rank,
                score=r["score"],
                stage_scores={"dense": r["score"]},
                title=r["title"],
                heading_path=r["heading_path"],
                page=r["page_start"],
                url=r["url"],
                source_type=r["source_type"],
                trust_level=r["trust_level"],
                text=r["text"],
            )
            for rank, r in enumerate(rows, 1)
        ]
