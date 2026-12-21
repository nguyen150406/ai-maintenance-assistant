"""Safety Gate interface (module-interfaces.md §4, proposed; owner M2, AMA-15). No LLM, no network."""

from __future__ import annotations

from typing import Literal, Protocol

from app.core.errors import ModuleError
from app.core.types import Decision, Dto, Slots


class SafetyDecision(Dto):
    check: Literal["input", "step"]
    decision: Decision
    rule_ids: list[str]  # e.g. ["SAF-ELEC-001"]; empty for ALLOW
    hazards: list[str]  # common.schema.json#/$defs/hazard
    message_key: str | None  # template id in safety-policy.md §6
    input_hash: str  # sha256 of the checked text; never the text itself
    rules_version: str  # git hash of rules.yaml


class StepCandidate(Dto):
    step_id: str
    text: str
    safety_level: Literal["safe", "caution", "technician_only"]
    hazards: list[str]
    card_id: str | None
    requires_power_off: bool = False


class SafetyError(ModuleError):
    pass


class SafetyGate(Protocol):
    def check_input(self, text: str, slots: Slots) -> SafetyDecision: ...
    def check_step(self, step: StepCandidate, slots: Slots) -> SafetyDecision: ...
