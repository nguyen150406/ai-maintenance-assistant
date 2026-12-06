"""Email + password accounts with server-side session tokens (openapi `auth`, FR-12).

ponytail: no login rate limit yet (openapi 429); the security task (AMA-52) adds it.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta
from functools import cache

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.core.web import ApiError
from app.modules.auth.tables import AuthToken, UserRow

COOKIE = "ama_session"
TOKEN_TTL = timedelta(days=14)  # = cookie Max-Age 1209600
_hasher = PasswordHasher()  # Argon2id with the library's current defaults


@cache
def _dummy_hash() -> str:  # verified when the email is unknown, so timing does not reveal accounts
    return _hasher.hash("not-a-real-password")


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def register(self, email: str, password: str) -> tuple[UserRow, str]:
        user = UserRow(email=email.strip().lower(), password_hash=_hasher.hash(password))
        self.db.add(user)
        try:
            self.db.flush()
        except IntegrityError:
            self.db.rollback()
            raise ApiError(409, "email_taken") from None
        return user, self._new_token(user)

    def login(self, email: str, password: str) -> tuple[UserRow, str]:
        user = self.db.scalar(select(UserRow).where(UserRow.email == email.strip().lower()))
        try:
            _hasher.verify(user.password_hash if user else _dummy_hash(), password)
        except VerificationError:
            user = None
        if user is None:
            raise ApiError(401, "invalid_credentials")
        return user, self._new_token(user)

    def _new_token(self, user: UserRow) -> str:
        token = secrets.token_urlsafe(32)
        self.db.add(
            AuthToken(token_hash=_token_hash(token), user_id=user.user_id, expires_at=utcnow() + TOKEN_TTL)
        )
        self.db.commit()
        return token

    def current_user(self, token: str | None) -> UserRow:
        row = self.db.get(AuthToken, _token_hash(token)) if token else None
        if row is None or row.expires_at <= utcnow():
            raise ApiError(401, "unauthorized")
        return self.db.get(UserRow, row.user_id)

    def logout(self, token: str) -> None:
        self.db.execute(delete(AuthToken).where(AuthToken.token_hash == _token_hash(token)))
        self.db.commit()

    def delete_account(self, user: UserRow) -> None:
        """Sessions, turns, uploads, work orders and tokens cascade; audit rows are anonymised."""
        self.db.delete(user)
        self.db.commit()
