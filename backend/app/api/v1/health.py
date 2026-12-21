from __future__ import annotations

from fastapi import APIRouter, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.web import ApiError

router = APIRouter(tags=["health"])


@router.get("/health/live")
def health_live():
    return {"status": "ok"}


@router.get("/health/ready")
def health_ready(request: Request):
    state = request.app.state
    try:
        with state.engine.connect() as conn:
            conn.execute(text("select 1"))
    except SQLAlchemyError:
        raise ApiError(503, "service_unavailable", "Cơ sở dữ liệu chưa sẵn sàng.") from None
    modules = {"db": "ok", **state.module_status}
    if state.retriever is not None:
        modules["retrieval"] = state.retriever.status
    status = "degraded" if any(v in ("degraded", "down") for v in modules.values()) else "ready"
    return {"status": status, "index_version": None, "modules": modules}
