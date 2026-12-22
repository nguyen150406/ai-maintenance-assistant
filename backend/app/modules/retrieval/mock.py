"""Fixture-backed retriever: every search returns the washer no-spin result."""

from __future__ import annotations

from app.core.types import HistoryItem, Slots, load_fixture
from app.modules.retrieval.interface import Filters, SearchResult, Understanding


class MockRetriever:
    def understand(self, text: str, slots: Slots, known: Slots | None = None) -> Understanding:
        missing = [n for n in ("category_id", "brand_id", "model_id") if getattr(slots, n) is None]
        return Understanding(
            slots=slots, language="vi", normalized_query=" ".join(text.lower().split()), missing_slots=missing
        )

    def search(self, query: str, filters: Filters, k: int = 10, round: int = 0) -> SearchResult:
        result = load_fixture(SearchResult, "search_result.washer_no_spin")
        trace = result.trace.model_copy(update={"query": query, "filters": filters, "round": round})
        return result.model_copy(update={"sections": result.sections[:k], "trace": trace})

    def rewrite(self, query: str, history: list[HistoryItem], slots: Slots, use_llm: bool) -> str:
        return query
