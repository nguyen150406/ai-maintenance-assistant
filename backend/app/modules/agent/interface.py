"""Agent interface, called only by `sessions` (module-interfaces.md §3, proposed; owner M2, AMA-27)."""

from __future__ import annotations

from typing import Protocol

from app.core.api_models import AssistantReply, OcrResult, SlotsPatch
from app.core.errors import ModuleError
from app.core.types import Dto, FsmState, HistoryItem, LlmCallMeta, Slots
from app.modules.retrieval.interface import RetrievalTrace
from app.modules.safety.interface import SafetyDecision


class SessionState(Dto):
    session_id: str
    fsm_state: FsmState
    slots: Slots
    history: list[HistoryItem]  # previous turns: role, text, kind, step_id
    agent_memory: dict  # opaque to sessions; persisted as JSON and passed back


class TurnRequest(Dto):
    message: str | None = None
    choice_id: str | None = None
    confirmed_slots: SlotsPatch | None = None
    ocr: OcrResult | None = None  # when the user confirms an upload


class TurnResult(Dto):
    reply: AssistantReply  # exactly the openapi AssistantReply
    new_state: FsmState
    slots: Slots
    agent_memory: dict
    retrieval_traces: list[RetrievalTrace]  # one per search round, persisted by sessions
    safety_decisions: list[SafetyDecision]  # every gate call, written to audit_log
    llm_calls: list[LlmCallMeta]  # model, tokens, latency, cache_hit (no text)


class AgentError(ModuleError):
    """`AgentError("invalid_transition")`: sessions answers 500 and keeps the old state."""


class Agent(Protocol):
    def handle_turn(self, state: SessionState, request: TurnRequest) -> TurnResult: ...
