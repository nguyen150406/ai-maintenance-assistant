"""Diagnostic session lifecycle: the single entry point to the agent (system-design.md §4.2)."""

from __future__ import annotations

import hashlib
import io
import math
import time
import uuid
from datetime import timedelta
from pathlib import Path
from uuid import UUID

from PIL import Image, ImageOps
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import api_models as api
from app.core.db import utcnow
from app.core.types import TERMINAL_STATES, HistoryItem, Slots
from app.core.web import ApiError
from app.modules.agent.interface import Agent, SessionState, TurnRequest
from app.modules.devices.interface import Catalog
from app.modules.ocr.interface import OcrEngine
from app.modules.sessions.tables import (
    AuditLog,
    DiagnosticSession,
    RetrievalTraceRow,
    SessionTurn,
    UploadRow,
)

NEW_TITLE = "Phiên chẩn đoán mới"
# The summary text is shown and copied as is, so it is Vietnamese (NFR-03); the JSON keeps the enums.
REASON_VI = {
    "causes_exhausted": "đã thử hết các nguyên nhân người dùng tự kiểm tra được",
    "escalate_if_matched": "có dấu hiệu cần kỹ thuật viên",
    "technician_only_step": "bước tiếp theo chỉ kỹ thuật viên được làm",
    "insufficient_evidence": "chưa đủ tài liệu đáng tin cậy",
    "turn_limit": "quá số lượt trao đổi",
    "safety_block": "tình huống nguy hiểm",
    "safety_error": "không kiểm tra được an toàn",
}
OUTCOME_VI = {
    "resolved": "đã khắc phục",
    "not_resolved": "chưa được",
    "skipped": "bỏ qua",
    "unknown": "chưa rõ",
}
_IMAGE_TYPES = {b"\xff\xd8\xff": ("image/jpeg", ".jpg"), b"\x89PNG\r\n\x1a\n": ("image/png", ".png")}
# The OCR model (Claude Haiku 5.5 vision) downscales any image over 2576 px on the long edge or 4784
# patches of 28x28 px, so shrinking to that loses nothing it would read and keeps a photo far under
# the API's 5 MB image limit. Base64 grows data by 4/3, hence 3.75 MB.
_MAX_EDGE, _MAX_PATCHES, _MAX_BYTES = 2576, 4784, 3_750_000
JPEG = ("image/jpeg", ".jpg")


def clean_image(data: bytes, kind: tuple[str, str]) -> tuple[bytes, tuple[str, str]]:
    """Apply the EXIF rotation, shrink to what the OCR model reads, re-encode without metadata.

    Raises ValueError if the bytes are not a decodable image.
    """
    try:
        with Image.open(io.BytesIO(data)) as src:
            img = ImageOps.exif_transpose(src)  # a new image: EXIF (GPS, device) is not carried over
    except (OSError, ValueError, Image.DecompressionBombError) as e:
        raise ValueError(str(e)) from e
    w, h = img.size
    s = min(1.0, _MAX_EDGE / max(w, h), math.sqrt(_MAX_PATCHES * 28 * 28 / (w * h)))
    while math.ceil(w * s / 28) * math.ceil(h * s / 28) > _MAX_PATCHES:
        s *= 0.99
    if s < 1:
        img = img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    if kind != JPEG:
        img.save(out, "PNG")
        if out.tell() <= _MAX_BYTES:
            return out.getvalue(), kind
        out, kind = io.BytesIO(), JPEG  # a large photo saved as PNG
    for quality in (95, 85):  # shortcut: two steps; 85 only for very noisy 3.7 MP photos
        out.seek(0), out.truncate()
        img.convert("RGB").save(out, "JPEG", quality=quality)
        if out.tell() <= _MAX_BYTES:
            break
    return out.getvalue(), kind


class SessionsService:
    def __init__(
        self,
        db: Session,
        agent: Agent,
        ocr: OcrEngine,
        catalog: Catalog,
        upload_dir: Path,
        upload_max_mb: int,
        upload_retention_days: int,
    ):
        self.db, self.agent, self.ocr, self.catalog = db, agent, ocr, catalog
        self.upload_dir, self.upload_max_mb = upload_dir, upload_max_mb
        self.retention = timedelta(days=upload_retention_days)

    # ------------------------------------------------------------------ queries
    def _own(self, user_id: UUID, session_id: UUID) -> DiagnosticSession:
        s = self.db.get(DiagnosticSession, session_id)
        if s is None or s.user_id != user_id:  # another user's session is "not found", never "forbidden"
            raise ApiError(404, "not_found")
        return s

    def _turns(self, session_id: UUID) -> list[SessionTurn]:
        q = select(SessionTurn).where(SessionTurn.session_id == session_id).order_by(SessionTurn.seq)
        return list(self.db.scalars(q))

    @staticmethod
    def _summary(s: DiagnosticSession) -> api.SessionSummary:
        return api.SessionSummary(
            session_id=s.session_id,
            title=s.title,
            state=s.fsm_state,
            slots=Slots.model_validate(s.slots),
            created_at=s.created_at,
            updated_at=s.updated_at,
            closed_at=s.closed_at,
        )

    @staticmethod
    def _turn(t: SessionTurn) -> api.Turn:
        return api.Turn(turn_id=t.turn_id, seq=t.seq, created_at=t.created_at, input=t.input, reply=t.reply)

    def list(self, user_id: UUID, page: int, page_size: int) -> api.SessionPage:
        where = DiagnosticSession.user_id == user_id
        total = self.db.scalar(select(func.count()).select_from(DiagnosticSession).where(where))
        rows = self.db.scalars(
            select(DiagnosticSession)
            .where(where)
            .order_by(DiagnosticSession.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [self._summary(s) for s in rows]
        return api.SessionPage(items=items, page=page, page_size=page_size, total=total)

    def get(self, user_id: UUID, session_id: UUID) -> api.SessionDetail:
        s = self._own(user_id, session_id)
        turns = [self._turn(t) for t in self._turns(s.session_id)]
        return api.SessionDetail(**self._summary(s).model_dump(), turns=turns)

    # ------------------------------------------------------------------ commands
    def create(self, user_id: UUID, body: api.SessionCreate) -> api.SessionCreated:
        now = utcnow()
        s = DiagnosticSession(
            session_id=uuid.uuid4(),
            user_id=user_id,
            title=NEW_TITLE,
            fsm_state="IDENTIFY",
            slots=Slots().model_dump(),
            agent_memory={},
            turn_count=0,
            created_at=now,
            updated_at=now,
        )
        self.db.add(s)
        turn = None
        if body.message is not None or body.slots is not None:
            turn = self._handle(s, api.TurnInput(message=body.message, confirmed_slots=body.slots))
        self.db.commit()
        return api.SessionCreated(session=self._summary(s), turn=turn)

    def post_turn(self, user_id: UUID, session_id: UUID, body: api.TurnInput) -> api.Turn:
        s = self._own(user_id, session_id)
        turn = self._handle(s, body)
        self.db.commit()
        return turn

    def _handle(self, s: DiagnosticSession, body: api.TurnInput) -> api.Turn:
        if s.fsm_state in TERMINAL_STATES:
            raise ApiError(409, "session_closed")
        started = time.perf_counter()
        turns = self._turns(s.session_id)
        last_reply = api.AssistantReply.model_validate(turns[-1].reply) if turns else None
        choices = {c.id: c.label for c in (last_reply.choices or [])} if last_reply else {}
        if body.choice_id is not None and body.choice_id not in choices:
            raise ApiError(
                422, "validation_error", details=[_field("choice_id", "not one of the offered choices")]
            )
        ocr = None
        if body.upload_id is not None:
            upload = self.db.get(UploadRow, body.upload_id)
            if upload is None or upload.session_id != s.session_id:
                raise ApiError(422, "validation_error", details=[_field("upload_id", "unknown upload")])
            ocr = api.OcrResult.model_validate(upload.ocr)

        state = SessionState(
            session_id=str(s.session_id),
            fsm_state=s.fsm_state,
            slots=Slots.model_validate(s.slots),
            history=[item for t in turns for item in _history(t)],
            agent_memory=s.agent_memory,
        )
        request = TurnRequest(
            message=body.message, choice_id=body.choice_id, confirmed_slots=body.confirmed_slots, ocr=ocr
        )
        result = self.agent.handle_turn(state, request)

        # One transaction: turn, traces, audit rows and the new session state (system-design.md §4.2).
        now = utcnow()
        row = SessionTurn(
            turn_id=uuid.uuid4(),
            session_id=s.session_id,
            seq=s.turn_count + 1,
            input=body.model_dump(mode="json", exclude_none=True),
            reply=result.reply.model_dump(mode="json", exclude_none=True),
            state_before=s.fsm_state,
            llm_calls=[c.model_dump() for c in result.llm_calls],
            latency_ms=int((time.perf_counter() - started) * 1000),
            created_at=now,
        )
        self.db.add(row)
        self.db.flush()  # traces and audit rows reference the turn
        for t in result.retrieval_traces:
            self.db.add(
                RetrievalTraceRow(
                    turn_id=row.turn_id,
                    round=t.round,
                    trace=t.model_dump(mode="json"),
                    index_version=t.index_version,
                )
            )
        for d in result.safety_decisions:
            self.db.add(
                AuditLog(
                    session_id=s.session_id,
                    turn_id=row.turn_id,
                    check_kind=d.check,
                    decision=d.decision,
                    rule_ids=d.rule_ids,
                    hazards=d.hazards,
                    input_hash=d.input_hash,
                    rules_version=d.rules_version,
                    created_at=now,
                )
            )
        s.fsm_state = result.new_state
        s.slots = result.slots.model_dump(mode="json")
        s.agent_memory = result.agent_memory
        s.turn_count += 1
        s.updated_at = now
        s.title = self._title(result.slots, s.title, body.message)
        if result.new_state in TERMINAL_STATES:
            s.closed_at = now
        return self._turn(row)

    def _title(self, slots: Slots, current: str, message: str | None) -> str:
        label = self.catalog.describe(slots)
        device = " ".join(p for p in (label.category, label.brand) if p)
        if device:
            return f"{device} · {label.symptoms[0].lower()}" if label.symptoms else device
        if current == NEW_TITLE and message:
            return message if len(message) <= 60 else message[:59] + "…"
        return current

    def upload(self, user_id: UUID, session_id: UUID, data: bytes) -> api.Upload:
        s = self._own(user_id, session_id)
        if s.fsm_state in TERMINAL_STATES:
            raise ApiError(409, "session_closed")
        if len(data) > self.upload_max_mb * 1024 * 1024:
            raise ApiError(413, "payload_too_large", f"Ảnh vượt quá {self.upload_max_mb} MB.")
        kind = next((v for magic, v in _IMAGE_TYPES.items() if data.startswith(magic)), None)
        if kind is None:  # content is sniffed; the file name and declared type are ignored
            raise ApiError(415, "unsupported_media_type")
        try:
            data, (content_type, ext) = clean_image(data, kind)
        except ValueError:  # right magic bytes, broken image
            raise ApiError(415, "unsupported_media_type") from None
        upload_id, now = uuid.uuid4(), utcnow()
        name = upload_id.hex + ext  # random name, never the client's
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        (self.upload_dir / name).write_bytes(data)
        ocr = self.ocr.extract(data, Slots.model_validate(s.slots))
        row = UploadRow(
            upload_id=upload_id,
            session_id=s.session_id,
            storage_name=name,
            sha256=hashlib.sha256(data).hexdigest(),
            content_type=content_type,
            size_bytes=len(data),
            ocr=ocr.model_dump(mode="json", exclude_none=True),
            created_at=now,
            expires_at=now + self.retention,
        )
        self.db.add(row)
        self.db.commit()
        return api.Upload(upload_id=upload_id, created_at=now, expires_at=row.expires_at, ocr=ocr)

    def delete(self, user_id: UUID, session_id: UUID) -> None:
        self._delete_where(DiagnosticSession.session_id == self._own(user_id, session_id).session_id)

    def delete_all(self, user_id: UUID) -> None:
        self._delete_where(DiagnosticSession.user_id == user_id)

    def _delete_where(self, where) -> None:
        """Rows cascade (turns, traces, uploads, work orders); audit rows are anonymised (SET NULL)."""
        ids = select(DiagnosticSession.session_id).where(where)
        files = list(self.db.scalars(select(UploadRow.storage_name).where(UploadRow.session_id.in_(ids))))
        self.db.execute(delete(DiagnosticSession).where(where))
        self.db.commit()
        for name in files:
            (self.upload_dir / name).unlink(missing_ok=True)

    # ------------------------------------------------------------------ escalation (EscalationSource)
    def escalation_summary(self, user_id: UUID, session_id: UUID) -> api.EscalationSummary:
        s = self._own(user_id, session_id)
        if s.fsm_state not in ("ESCALATED", "BLOCKED"):
            raise ApiError(409, "not_escalated")
        turns = self._turns(s.session_id)
        last = api.AssistantReply.model_validate(turns[-1].reply)
        default_reason = "safety_block" if s.fsm_state == "BLOCKED" else "causes_exhausted"
        reason = last.escalation.reason if last.escalation else default_reason
        label = self.catalog.describe(Slots.model_validate(s.slots))
        steps = []
        for i, t in enumerate(turns):
            step = t.reply.get("step")
            if step:
                answer = turns[i + 1].input.get("choice_id") if i + 1 < len(turns) else None
                outcome = answer if answer in ("resolved", "not_resolved") else "unknown"
                steps.append(api.StepTried(text=step["text"], outcome=outcome))
        support = (last.escalation.support if last.escalation else None) or label.support
        device = api.DeviceInfo(category=label.category, brand=label.brand, model_code=label.model_code)
        device_text = " ".join(p for p in (device.category, device.brand, device.model_code) if p) or "?"
        text = "\n".join(
            [
                f"Thiết bị: {device_text}",
                f"Triệu chứng: {', '.join(label.symptoms) or '?'}",
                f"Mã lỗi: {', '.join(label.error_codes) or 'không có'}",
                f"Lý do chuyển kỹ thuật viên: {REASON_VI[reason]}",
                *[f"- {st.text} ({OUTCOME_VI[st.outcome]})" for st in steps],
            ]
        )
        return api.EscalationSummary(
            session_id=s.session_id,
            state=s.fsm_state,
            reason=reason,
            device=device,
            symptoms=label.symptoms,
            error_codes=label.error_codes,
            steps_tried=steps,
            support=support,
            generated_at=utcnow(),
            text=text,
        )


def _field(name: str, msg: str) -> dict:
    return {"loc": ["body", name], "msg": msg, "type": "value_error"}


def _history(t: SessionTurn) -> list[HistoryItem]:
    inp, reply = t.input, t.reply
    user_text = inp.get("message") or inp.get("choice_id") or f"confirmed: {inp.get('confirmed_slots')}"
    return [
        HistoryItem(role="user", text=user_text),
        HistoryItem(
            role="assistant",
            text=reply["message"],
            kind=reply["kind"],
            step_id=(reply.get("step") or {}).get("step_id"),
        ),
    ]
