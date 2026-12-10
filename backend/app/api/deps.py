"""FastAPI dependencies: database session, current user and service wiring (DI lives here and in main.py)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.modules.auth.service import COOKIE, AuthService
from app.modules.auth.tables import UserRow
from app.modules.sessions.service import SessionsService
from app.modules.work_orders.service import WorkOrdersService

_cookie = APIKeyCookie(name=COOKIE, auto_error=False)  # documents cookieAuth; 401 is ours


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.sessionmaker() as db:
        yield db


Db = Annotated[Session, Depends(get_db)]
Token = Annotated[str | None, Depends(_cookie)]


def get_auth(db: Db) -> AuthService:
    return AuthService(db)


Auth = Annotated[AuthService, Depends(get_auth)]


def get_current_user(auth: Auth, token: Token) -> UserRow:
    return auth.current_user(token)


CurrentUser = Annotated[UserRow, Depends(get_current_user)]


def get_sessions(request: Request, db: Db) -> SessionsService:
    st, cfg = request.app.state, request.app.state.settings
    return SessionsService(
        db, st.agent, st.ocr, st.catalog, cfg.upload_dir, cfg.upload_max_mb, cfg.upload_retention_days
    )


Sessions = Annotated[SessionsService, Depends(get_sessions)]


def get_work_orders(db: Db, sessions: Sessions) -> WorkOrdersService:
    return WorkOrdersService(db, sessions)


WorkOrders = Annotated[WorkOrdersService, Depends(get_work_orders)]
