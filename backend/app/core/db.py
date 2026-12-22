"""SQLAlchemy base, column types and engine (docs/02-architecture/database-erd.md).

Types are portable so the tests run on SQLite; production is PostgreSQL (JSONB, timestamptz).
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, MetaData, create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

Json = JSON().with_variant(JSONB(), "postgresql")


class UtcDateTime(TypeDecorator):
    """timestamptz that always comes back timezone-aware (SQLite drops the zone)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {dict: Json, list: Json, datetime: UtcDateTime}


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        # One writer at a time, and a turn writes while the LLM answers: wait for it instead of failing (dev only).
        engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})

        @event.listens_for(engine, "connect")
        def _foreign_keys_on(dbapi_conn, _):  # SQLite ignores ON DELETE without this
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        return engine
    # connect_timeout: readiness and requests fail fast when the database is down.
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})
