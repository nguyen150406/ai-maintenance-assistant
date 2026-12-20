"""Scripted agent for frontend work and API tests. It only replays the fixtures:

hazard words -> BLOCKED · choice `resolved` -> RESOLVED · choice `not_resolved` -> ESCALATED ·
first turn -> clarifying question · later turns -> one guided step. Confirmed slots are applied.
"""

from __future__ import annotations

from app.core.api_models import AssistantReply, EscalationInfo, SafetyOutcome
from app.core.types import Slots, load_fixture
from app.modules.agent.interface import SessionState, TurnRequest, TurnResult
from app.modules.safety.mock import HAZARD_WORDS


def apply_confirmed(slots: Slots, request: TurnRequest) -> Slots:
    if request.confirmed_slots is None:
        return slots
    patch = request.confirmed_slots.model_dump(exclude_unset=True)
    confirmed = list(dict.fromkeys([*slots.confirmed, *patch]))
    return slots.model_copy(update={**patch, "confirmed": confirmed})


class MockAgent:
    def handle_turn(self, state: SessionState, request: TurnRequest) -> TurnResult:
        text = (request.message or "").lower()
        if any(w in text for w in HAZARD_WORDS):
            result = load_fixture(TurnResult, "turn_result.blocked")
        elif request.choice_id == "resolved":
            result = self._final(
                state, "resolved", "Rất vui vì thiết bị đã hoạt động lại. Phiên chẩn đoán kết thúc."
            )
        elif request.choice_id == "not_resolved":
            result = self._final(
                state, "escalated", "Các bước tự kiểm tra chưa khắc phục được. Bạn nên gọi kỹ thuật viên."
            )
        else:
            result = load_fixture(TurnResult, "turn_result.step" if state.history else "turn_result.question")
        slots = apply_confirmed(state.slots if state.slots.category_id else result.slots, request)
        reply = result.reply.model_copy(update={"slots": slots})
        return result.model_copy(update={"slots": slots, "reply": reply})

    @staticmethod
    def _final(state: SessionState, kind: str, message: str) -> TurnResult:
        new_state = {"resolved": "RESOLVED", "escalated": "ESCALATED"}[kind]
        reply = AssistantReply(
            kind=kind,
            state=new_state,
            message=message,
            citations=[],
            warnings=[],
            safety=SafetyOutcome(decision="ALLOW", rule_ids=[]),
            slots=state.slots,
            escalation=EscalationInfo(reason="causes_exhausted") if kind == "escalated" else None,
            degraded=[],
        )
        return TurnResult(
            reply=reply,
            new_state=new_state,
            slots=state.slots,
            agent_memory=state.agent_memory,
            retrieval_traces=[],
            safety_decisions=[],
            llm_calls=[],
        )
