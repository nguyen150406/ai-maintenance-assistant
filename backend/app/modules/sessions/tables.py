"""Tables owned by `sessions` (database-erd.md §2)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CHAR, CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, utcnow

_STATES = "'IDENTIFY','SAFETY_CHECK','RETRIEVE','DIAGNOSE','GUIDE','VERIFY','RESOLVED','ESCALATED','BLOCKED'"


class DiagnosticSession(Base):
    __tablename__ = "diagnostic_sessions"
    __table_args__ = (
        CheckConstraint(f"fsm_state IN ({_STATES})", name="fsm_state"),
        Index(None, "user_id", "updated_at"),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    fsm_state: Mapped[str] = mapped_column(String(20))
    slots: Mapped[dict]  # openapi Slots
    agent_memory: Mapped[dict]  # opaque to sessions (module-interfaces.md §3)
    turn_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow)
    closed_at: Mapped[datetime | None]  # set on a terminal state


class SessionTurn(Base):
    __tablename__ = "session_turns"
    __table_args__ = (UniqueConstraint("session_id", "seq"),)

    turn_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("diagnostic_sessions.session_id", ondelete="CASCADE")
    )
    seq: Mapped[int]
    input: Mapped[dict]  # openapi TurnInput
    reply: Mapped[dict]  # openapi AssistantReply
    state_before: Mapped[str] = mapped_column(String(20))
    llm_calls: Mapped[list]  # LlmCallMeta, no text
    latency_ms: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class RetrievalTraceRow(Base):
    __tablename__ = "retrieval_traces"
    __table_args__ = (UniqueConstraint("turn_id", "round"),)

    trace_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    turn_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("session_turns.turn_id", ondelete="CASCADE"))
    round: Mapped[int]
    trace: Mapped[dict]  # module-interfaces RetrievalTrace
    index_version: Mapped[str] = mapped_column(String(64))


class UploadRow(Base):
    __tablename__ = "uploads"

    upload_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("diagnostic_sessions.session_id", ondelete="CASCADE"), index=True
    )
    storage_name: Mapped[str] = mapped_column(String(64))  # random file name in UPLOAD_DIR
    sha256: Mapped[str] = mapped_column(CHAR(64))
    content_type: Mapped[str] = mapped_column(String(32))
    size_bytes: Mapped[int]
    ocr: Mapped[dict]  # openapi OcrResult
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(index=True)


class AuditLog(Base):
    __tablename__ = "audit_log"

    audit_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("diagnostic_sessions.session_id", ondelete="SET NULL")
    )
    turn_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("session_turns.turn_id", ondelete="SET NULL")
    )
    check_kind: Mapped[str] = mapped_column(String(10))  # input | step
    decision: Mapped[str] = mapped_column(String(20))
    rule_ids: Mapped[list]
    hazards: Mapped[list]
    input_hash: Mapped[str] = mapped_column(CHAR(64))
    rules_version: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
