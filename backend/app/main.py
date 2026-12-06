"""FastAPI app factory: settings, database, module wiring and routers (system-design.md §2.2).

AI modules are wired to their mocks until their real implementations land; readiness reports
them as `mock`. Endpoints follow docs/03-api/openapi.yaml (checked by app/tests/test_contract.py).
"""

from __future__ import annotations

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from app.api.v1 import auth, catalog, health, sessions, work_orders
from app.core import web
from app.core.db import make_engine
from app.core.settings import FIXTURES_DIR, Settings, get_settings
from app.modules.agent.mock import MockAgent
from app.modules.devices.service import FileCatalog
from app.modules.ocr.mock import MockOcrEngine


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="AMA API", version="0.1.0")
    state = app.state
    state.settings = settings
    state.engine = make_engine(settings.database_url)
    state.sessionmaker = sessionmaker(state.engine, expire_on_commit=False)
    state.catalog = FileCatalog(settings.vocab_dir, FIXTURES_DIR / "vocab")
    state.agent = MockAgent()
    state.ocr = MockOcrEngine()
    state.module_status = {
        "devices": state.catalog.status,
        "agent": "mock",
        "ocr": "mock",
        "llm": "mock" if settings.llm_provider == "mock" else "ok",
    }

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "Location"],
    )
    web.install(app)
    api = APIRouter(prefix="/api/v1")
    for module in (health, auth, catalog, sessions, work_orders):
        api.include_router(module.router)
    app.include_router(api)
    return app


app = create_app()
