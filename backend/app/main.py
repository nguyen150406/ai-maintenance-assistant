"""FastAPI app factory. Routers and DI wiring grow here in the backend skeleton task.

Health endpoints follow docs/03-api/openapi.yaml (`/api/v1/health/live`, `/api/v1/health/ready`).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.settings import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    pg = settings.database_url.startswith("postgresql")
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3} if pg else {},  # readiness must answer fast
    )
    app = FastAPI(title="AMA API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    api = APIRouter(prefix="/api/v1")

    @api.get("/health/live", tags=["health"])
    def health_live():
        return {"status": "ok"}

    @api.get("/health/ready", tags=["health"])
    def health_ready():
        try:
            with engine.connect() as conn:
                conn.execute(text("select 1"))
        except SQLAlchemyError:
            return JSONResponse(
                status_code=503,
                content={
                    "code": "service_unavailable",
                    "message": "Cơ sở dữ liệu chưa sẵn sàng.",
                    "request_id": uuid.uuid4().hex,
                },
            )
        modules = {"db": "ok", "llm": "mock" if settings.llm_provider == "mock" else "ok"}
        status = "degraded" if any(v in ("degraded", "down") for v in modules.values()) else "ready"
        return {"status": status, "index_version": None, "modules": modules}

    app.include_router(api)
    return app


app = create_app()
