from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app.api.deps import Auth, CurrentUser, Sessions, Token
from app.core.api_models import Credentials, User
from app.modules.auth.service import COOKIE, TOKEN_TTL
from app.modules.auth.tables import UserRow

router = APIRouter(prefix="/auth", tags=["auth"])


def _user(u: UserRow) -> User:
    return User(user_id=u.user_id, email=u.email, created_at=u.created_at)


def _set_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(TOKEN_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=request.app.state.settings.app_env == "demo",
        path="/",
    )


@router.post("/register", status_code=201, response_model=User)
def register(body: Credentials, auth: Auth, request: Request, response: Response):
    user, token = auth.register(body.email, body.password)
    _set_cookie(request, response, token)
    return _user(user)


@router.post("/login", response_model=User)
def login(body: Credentials, auth: Auth, request: Request, response: Response):
    user, token = auth.login(body.email, body.password)
    _set_cookie(request, response, token)
    return _user(user)


@router.post("/logout", status_code=204)
def logout(user: CurrentUser, auth: Auth, token: Token, response: Response):
    auth.logout(token)
    response.delete_cookie(COOKIE, path="/")


@router.get("/me", response_model=User)
def get_me(user: CurrentUser):
    return _user(user)


@router.delete("/me", status_code=204)
def delete_me(user: CurrentUser, auth: Auth, sessions: Sessions, response: Response):
    sessions.delete_all(user.user_id)  # removes photo files too
    auth.delete_account(user)
    response.delete_cookie(COOKIE, path="/")
