"""Safety Gate on the rule table of data/pipeline/safety.py (safety-policy.md). No LLM, no network."""

from __future__ import annotations

import hashlib
from pathlib import Path

from app.core.pipeline import safety
from app.core.types import Slots
from app.modules.safety.interface import SafetyDecision, StepCandidate

RULES_VERSION = hashlib.sha256(Path(safety.__file__).read_bytes()).hexdigest()[:12]


def message(key: str | None, language: str) -> str:
    """The template of a message key (safety-policy.md §6), shown as written."""
    return safety.MESSAGES[key][language == "en"] if key else ""


class RuleSafetyGate:
    def check_input(self, text: str, slots: Slots) -> SafetyDecision:
        return self._decision("input", text, safety.check(text))

    def check_step(self, step: StepCandidate, slots: Slots) -> SafetyDecision:
        found = safety.check(step.text, step=True)
        if step.safety_level == "technician_only":  # always, whatever the words say (SAF-STEP-001)
            found = {
                "decision": "ESCALATE",
                "rule_ids": ["SAF-STEP-001"],
                "hazards": sorted({*found["hazards"], *step.hazards}),
                "message_key": "escalate_technician",
            }
        elif step.requires_power_off and found["decision"] == "ALLOW":
            found = {
                "decision": "ALLOW_WITH_WARNING",
                "rule_ids": ["SAF-STEP-002"],
                "hazards": ["electrical"],
                "message_key": "warn_power_off",
            }
        return self._decision("step", step.text, found)

    @staticmethod
    def _decision(check: str, text: str, found: dict) -> SafetyDecision:
        return SafetyDecision(
            check=check,
            decision=found["decision"],
            rule_ids=found["rule_ids"],
            hazards=found["hazards"],
            message_key=found["message_key"],
            input_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            rules_version=RULES_VERSION,
        )
