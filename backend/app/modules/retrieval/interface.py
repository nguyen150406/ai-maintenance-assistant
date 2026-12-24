"""Retrieval interface (module-interfaces.md §5, proposed).

Owners: M1 facade and lexical, M2 dense and rerank, M3 query understanding and fusion.
"""

from __future__ import annotations

from typing import Literal, Protocol

from app.core.errors import ModuleError
from app.core.types import Degraded, Dto, HistoryItem, Slots


class Understanding(Dto):
    slots: Slots  # extracted; never marks anything as confirmed
    language: Literal["vi", "en"]
    normalized_query: str
    missing_slots: list[str]  # slots that would narrow retrieval


class Filters(Dto):
    category_id: str | None = None
    brand_id: str | None = None
    model_id: str | None = None  # matches compatible models (data-knowledge-base.md)
    error_code_id: str | None = None
    source_types: list[str] | None = None


class RetrievedSection(Dto):
    section_id: str
    document_id: str
    rank: int  # 1-based, final order
    score: float  # final-stage score
    stage_scores: dict[str, float]  # {"lexical": .., "dense": .., "rrf": .., "rerank": ..}
    title: str
    heading_path: list[str]
    page: int | None
    url: str | None
    source_type: str
    trust_level: str
    text: str  # section text, used by rag; never sent to the frontend whole
    brand_ids: list[str] = []  # empty = written for every brand
    publisher: str | None = None


class RetrievalTrace(Dto):
    round: int  # 0 = first search, 1..2 = corrective rounds
    query: str
    rewritten_query: str | None
    filters: Filters
    index_version: str
    config_hash: str
    top: list[tuple[str, float]]  # (section_id, score) of the final top-k: one TREC run line each
    latency_ms: dict[str, int]  # per stage
    degraded: list[Degraded]


class SearchResult(Dto):
    sections: list[RetrievedSection]
    trace: RetrievalTrace


class RetrievalError(ModuleError):
    pass


class Retriever(Protocol):
    def understand(self, text: str, slots: Slots, known: Slots | None = None) -> Understanding: ...
    def search(self, query: str, filters: Filters, k: int = 10, round: int = 0) -> SearchResult: ...
    def rewrite(self, query: str, history: list[HistoryItem], slots: Slots, use_llm: bool) -> str: ...
