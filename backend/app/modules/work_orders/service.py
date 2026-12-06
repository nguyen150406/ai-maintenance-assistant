"""Saved work orders for escalated sessions (FR-11, Could)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import api_models as api
from app.core.db import utcnow
from app.core.web import ApiError
from app.modules.sessions.interface import EscalationSource
from app.modules.work_orders.tables import WorkOrderRow

TRANSITIONS = {"OPEN": {"IN_PROGRESS", "CANCELLED"}, "IN_PROGRESS": {"DONE", "CANCELLED"}}


def _out(w: WorkOrderRow) -> api.WorkOrder:
    return api.WorkOrder(
        work_order_id=w.work_order_id,
        session_id=w.session_id,
        status=w.status,
        note=w.note,
        summary=w.summary,
        created_at=w.created_at,
        updated_at=w.updated_at,
    )


class WorkOrdersService:
    def __init__(self, db: Session, sessions: EscalationSource):
        self.db, self.sessions = db, sessions

    def _own(self, user_id: UUID, work_order_id: UUID) -> WorkOrderRow:
        w = self.db.get(WorkOrderRow, work_order_id)
        if w is None or w.user_id != user_id:
            raise ApiError(404, "not_found")
        return w

    def create(self, user_id: UUID, body: api.WorkOrderCreate) -> api.WorkOrder:
        summary = self.sessions.escalation_summary(user_id, body.session_id)  # 404 / 409 not_escalated
        if self.db.scalar(
            select(WorkOrderRow.work_order_id).where(WorkOrderRow.session_id == body.session_id)
        ):
            raise ApiError(409, "work_order_exists")
        now = utcnow()
        w = WorkOrderRow(
            user_id=user_id,
            session_id=body.session_id,
            status="OPEN",
            note=body.note,
            summary=summary.model_dump(mode="json", exclude_none=True),
            created_at=now,
            updated_at=now,
        )
        self.db.add(w)
        self.db.commit()
        return _out(w)

    def list(self, user_id: UUID, page: int, page_size: int) -> api.WorkOrderPage:
        where = WorkOrderRow.user_id == user_id
        total = self.db.scalar(select(func.count()).select_from(WorkOrderRow).where(where))
        rows = self.db.scalars(
            select(WorkOrderRow)
            .where(where)
            .order_by(WorkOrderRow.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return api.WorkOrderPage(items=[_out(w) for w in rows], page=page, page_size=page_size, total=total)

    def get(self, user_id: UUID, work_order_id: UUID) -> api.WorkOrder:
        return _out(self._own(user_id, work_order_id))

    def update(self, user_id: UUID, work_order_id: UUID, body: api.WorkOrderUpdate) -> api.WorkOrder:
        w = self._own(user_id, work_order_id)
        if body.status is not None and body.status != w.status:
            if body.status not in TRANSITIONS.get(w.status, set()):
                raise ApiError(409, "invalid_status_transition")
            w.status = body.status
        if "note" in body.model_fields_set:
            w.note = body.note
        w.updated_at = utcnow()
        self.db.commit()
        return _out(w)
