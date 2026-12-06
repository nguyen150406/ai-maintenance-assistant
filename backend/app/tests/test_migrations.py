"""Alembic migrations create exactly the schema the models describe (database-erd.md)."""

from __future__ import annotations

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext

from app.core.db import Base, make_engine
from app.core.settings import REPO_ROOT
from app.modules.auth import tables as _auth  # noqa: F401
from app.modules.sessions import tables as _sessions  # noqa: F401
from app.modules.work_orders import tables as _work_orders  # noqa: F401


def _config(url: str) -> Config:
    cfg = Config(str(REPO_ROOT / "backend" / "alembic.ini"))
    cfg.attributes.update(url=url, configure_logger=False)
    return cfg


def test_migrations_match_models(tmp_path):
    url = f"sqlite:///{tmp_path / 'm.db'}"
    command.upgrade(_config(url), "head")
    engine = make_engine(url)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == [], f"models and migrations differ; run `alembic revision --autogenerate`: {diff}"
    command.downgrade(_config(url), "base")
    engine.dispose()
