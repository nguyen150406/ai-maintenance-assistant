"""Alembic environment: URL from app settings, metadata from every module's tables.py."""

from logging.config import fileConfig

from alembic import context

from app.core.db import Base, make_engine
from app.core.settings import get_settings
from app.modules.auth import tables as _auth  # noqa: F401  (register tables on Base.metadata)
from app.modules.sessions import tables as _sessions  # noqa: F401
from app.modules.work_orders import tables as _work_orders  # noqa: F401

config = context.config
if config.config_file_name and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

url = config.attributes.get("url") or get_settings().database_url
with make_engine(url).connect() as connection:
    # Only the default schema is managed here. The `kb` schema belongs to the data pipeline
    # (data/pipeline/kb_schema.sql); include_schemas stays off so autogenerate never drops it.
    # Turning it on needs an include_name filter that skips "kb" (database-erd.md §4).
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
