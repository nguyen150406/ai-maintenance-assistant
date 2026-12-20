"""Fixture-backed generator: the washer no-spin step, evidence always sufficient."""

from __future__ import annotations

from app.core.types import Slots, load_fixture
from app.modules.rag.interface import EvidenceAssessment, GenerationResult
from app.modules.retrieval.interface import RetrievedSection


class MockGenerator:
    def assess_evidence(self, query: str, sections: list[RetrievedSection]) -> EvidenceAssessment:
        ids = [s.section_id for s in sections]
        verdict = "SUFFICIENT" if ids else "INSUFFICIENT"
        return EvidenceAssessment(verdict=verdict, reason="mock", supporting_section_ids=ids[:1])

    def generate_steps(
        self, cause: str, sections: list[RetrievedSection], slots: Slots, done_step_ids: list[str]
    ) -> GenerationResult:
        result = load_fixture(GenerationResult, "generation_result.washer_no_spin")
        steps = [s for s in result.steps if s.step_id not in done_step_ids]
        return result.model_copy(update={"steps": steps})

    def abstain(self, reason: str, slots: Slots) -> str:
        return "Chưa đủ tài liệu đáng tin cậy để hướng dẫn tiếp. Bạn nên liên hệ trung tâm bảo hành."
