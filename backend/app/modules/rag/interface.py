"""Grounded generation interface (module-interfaces.md §6, proposed; owner M3, AMA-13)."""

from __future__ import annotations

from typing import Literal, Protocol

from app.core.errors import ModuleError
from app.core.pipeline import context
from app.core.types import Degraded, Dto, LlmCallMeta, SlotName, Slots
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
    requires_power_off: bool = False


class GenerationResult(Dto):
    steps: list[GeneratedStep]  # uncited or invalid steps already dropped
    dropped: int  # steps removed by the citation validator
    llm_used: bool  # False in evidence-only mode
    degraded: list[Degraded]
    answer: str = ""  # direct answer to the question, shown above the first step; "" = none
    answer_section_ids: list[str] = []
    missing_slot: SlotName | None = None  # the one thing the right answer still depends on
    llm_calls: list[LlmCallMeta] = []


class RagError(ModuleError):
    pass


class Generator(Protocol):
    def assess_evidence(self, query: str, sections: list[RetrievedSection]) -> EvidenceAssessment: ...
    def generate_steps(
        self, cause: str, sections: list[RetrievedSection], slots: Slots, done_step_ids: list[str]
    ) -> GenerationResult: ...
    def read_message(self, case: context.Case, said: str, vocab) -> tuple[dict | None, list[LlmCallMeta]]: ...
    def follow_up(
        self, case: context.Case, kind: str, sections: list[RetrievedSection], lang: str, question: str | None
    ) -> GenerationResult: ...
    def abstain(self, reason: str, slots: Slots) -> str: ...
