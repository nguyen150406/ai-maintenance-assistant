"""Grounded generation interface (module-interfaces.md §6, proposed; owner M3, AMA-13)."""

from __future__ import annotations

from typing import Literal, Protocol

from app.core.errors import ModuleError
from app.core.types import Degraded, Dto, Slots
from app.modules.retrieval.interface import RetrievedSection


class EvidenceAssessment(Dto):
    verdict: Literal["SUFFICIENT", "INSUFFICIENT", "CONFLICTING"]
    reason: str
    supporting_section_ids: list[str]


class GeneratedStep(Dto):
    step_id: str
    text: str
    citation_section_ids: list[str]  # ≥ 1; each must be in the evidence passed in (NFR-02)
    safety_level: Literal["safe", "caution", "technician_only"]
    hazards: list[str]
    card_id: str | None


class GenerationResult(Dto):
    steps: list[GeneratedStep]  # uncited or invalid steps already dropped
    dropped: int  # steps removed by the citation validator
    llm_used: bool  # False in evidence-only mode
    degraded: list[Degraded]


class RagError(ModuleError):
    pass


class Generator(Protocol):
    def assess_evidence(self, query: str, sections: list[RetrievedSection]) -> EvidenceAssessment: ...
    def generate_steps(
        self, cause: str, sections: list[RetrievedSection], slots: Slots, done_step_ids: list[str]
    ) -> GenerationResult: ...
    def abstain(self, reason: str, slots: Slots) -> str: ...
