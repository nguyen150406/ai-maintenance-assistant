from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Body, Query, Request, UploadFile
from fastapi.responses import JSONResponse

from app.api.deps import CurrentUser, Sessions
from app.core import api_models as api

router = APIRouter(prefix="/sessions", tags=["sessions"])
PageQ = Annotated[int, Query(ge=1)]
PageSizeQ = Annotated[int, Query(ge=1, le=50)]
NONE = {"response_model_exclude_none": True}


@router.get("", response_model=api.SessionPage, **NONE)
def list_sessions(user: CurrentUser, sessions: Sessions, page: PageQ = 1, page_size: PageSizeQ = 20):
    return sessions.list(user.user_id, page, page_size)


@router.post("", status_code=201, response_model=api.SessionCreated, **NONE)
def create_session(
    request: Request,
    user: CurrentUser,
    sessions: Sessions,
    body: Annotated[api.SessionCreate | None, Body()] = None,
):
    if body and (body.message or body.slots):
        request.app.state.quota.take(user.user_id)
    created = sessions.create(user.user_id, body or api.SessionCreate())
    content = created.model_dump(mode="json", exclude_none=True)
    content.setdefault("turn", None)  # `turn` is required and nullable: keep the explicit null
    location = f"/api/v1/sessions/{created.session.session_id}"
    return JSONResponse(status_code=201, content=content, headers={"Location": location})


@router.delete("", status_code=204)
def delete_all_sessions(user: CurrentUser, sessions: Sessions):
    sessions.delete_all(user.user_id)


@router.get("/{session_id}", response_model=api.SessionDetail, **NONE)
def get_session(session_id: UUID, user: CurrentUser, sessions: Sessions):
    return sessions.get(user.user_id, session_id)


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: UUID, user: CurrentUser, sessions: Sessions):
    sessions.delete(user.user_id, session_id)


@router.post("/{session_id}/turns", response_model=api.Turn, **NONE)
def post_turn(session_id: UUID, body: api.TurnInput, request: Request, user: CurrentUser, sessions: Sessions):
    if body.choice_id not in ("resolved", "not_resolved"):  # the next step of a plan is already written
        request.app.state.quota.take(user.user_id)
    return sessions.post_turn(user.user_id, session_id, body)


@router.post("/{session_id}/uploads", status_code=201, response_model=api.Upload, **NONE)
def upload_photo(session_id: UUID, file: UploadFile, request: Request, user: CurrentUser, sessions: Sessions):
    request.app.state.quota.take(user.user_id)
    # ponytail: reads the whole file (≤ UPLOAD_MAX_MB) before checking; a proxy limit can cap it earlier.
    return sessions.upload(user.user_id, session_id, file.file.read())


@router.get(
    "/{session_id}/escalation-summary", response_model=api.EscalationSummary, tags=["work-orders"], **NONE
)
def get_escalation_summary(session_id: UUID, user: CurrentUser, sessions: Sessions):
    return sessions.escalation_summary(user.user_id, session_id)
