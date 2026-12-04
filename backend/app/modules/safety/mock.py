"""Fixture-backed Safety Gate: blocks on a few obvious hazard words, otherwise allows."""

from __future__ import annotations

from app.core.types import Slots, load_fixture
from app.modules.safety.interface import SafetyDecision, StepCandidate

HAZARD_WORDS = ("khét", "tia lửa", "khói", "cháy", "rò điện", "giật điện", "mùi gas")


class MockSafetyGate:
    def check_input(self, text: str, slots: Slots) -> SafetyDecision:
        hit = any(w in text.lower() for w in HAZARD_WORDS)
        return load_fixture(SafetyDecision, "safety_decision.block" if hit else "safety_decision.allow")

    def check_step(self, step: StepCandidate, slots: Slots) -> SafetyDecision:
        decision = load_fixture(SafetyDecision, "safety_decision.allow")
        return decision.model_copy(update={"check": "step"})
