"""Grounded generation: one LLM call that returns a direct answer and cited steps (data/pipeline/steps.py)."""

from __future__ import annotations

import logging

from app.core.pipeline import steps
from app.core.types import LlmCallMeta, Slots
from app.modules.llm.interface import ChatRequest, LlmClient, LlmError, LlmUnavailable, Message
from app.modules.rag.interface import EvidenceAssessment, GeneratedStep, GenerationResult
from app.modules.retrieval.interface import RetrievedSection

log = logging.getLogger(__name__)
TOP_K = 5  # sections in the context, as in the experiments
SLOT_OF = {
    "category": "category_id",
    "brand": "brand_id",
    "model": "model_id",
    "error_code": "error_code_id",
}
ABSTAIN = "Mình chưa có hướng dẫn đủ tin cậy cho trường hợp này, nên không đoán bừa."


class LlmGenerator:
    def __init__(self, llm: LlmClient):
        self.llm = llm

    def assess_evidence(self, query: str, sections: list[RetrievedSection]) -> EvidenceAssessment:
        # The generation call itself says whether the sections answer the question; a separate judge waits for
        # human labels (eval/EXPERIMENTS.md, G5). Only "nothing was found" is decided here.
        return EvidenceAssessment(
            verdict="SUFFICIENT" if sections else "INSUFFICIENT",
            reason="" if sections else "no section matches the device",
            supporting_section_ids=[s.section_id for s in sections[:TOP_K]],
        )

    def generate_steps(
        self, cause: str, sections: list[RetrievedSection], slots: Slots, done_step_ids: list[str]
    ) -> GenerationResult:
        """`cause` is the user's problem in their own words. No steps and no answer = abstain."""
        sections = sections[:TOP_K]
        passages = steps.block(
            [(s.heading_path or [s.title], s.publisher or s.title, s.text) for s in sections]
        )
        prompt = steps.messages(cause, passages, steps.reply_language(cause))
        try:
            out = self.llm.chat(
                ChatRequest(messages=[Message(**m) for m in prompt], max_tokens=2048, purpose="rag.generate")
            )
        except (LlmUnavailable, LlmError) as e:
            log.warning("rag.generate failed: %s", type(e).__name__)
            return GenerationResult(steps=[], dropped=0, llm_used=False, degraded=["llm_unavailable"])
        call = LlmCallMeta(
            model=out.model,
            purpose="rag.generate",
            latency_ms=out.latency_ms,
            cache_hit=out.cache_hit,
            **out.usage.model_dump(),
        )
        try:
            got = steps.parse(out.content, len(sections))
        except ValueError:
            log.warning("rag.generate returned no JSON object")
            return GenerationResult(
                steps=[], dropped=0, llm_used=False, degraded=["llm_unavailable"], llm_calls=[call]
            )
        ids = [s.section_id for s in sections]
        return GenerationResult(
            steps=[
                GeneratedStep(
                    step_id=f"s{n}",
                    text=s["text"],
                    citation_section_ids=[ids[i - 1] for i in s["sources"]],
                    safety_level="technician_only"
                    if s["technician"]
                    else "caution"
                    if s["power_off"]
                    else "safe",
                    hazards=[],
                    card_id=None,
                    requires_power_off=s["power_off"],
                )
                for n, s in enumerate(got["steps"], 1)
            ],
            dropped=got["dropped"],
            llm_used=True,
            degraded=[],
            answer=got["answer"],
            answer_section_ids=[ids[i - 1] for i in got["answer_sources"]] if got["answerable"] else [],
            missing_slot=SLOT_OF.get(got["ask"]),
            llm_calls=[call],
        )

    def abstain(self, reason: str, slots: Slots) -> str:
        return ABSTAIN
