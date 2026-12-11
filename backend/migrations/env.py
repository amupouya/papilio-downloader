"""Run native Alembic migrations using Papilio's table discovery."""

from asyncio import run
from importlib import import_module

from alembic import context
from papilio.core.bootstrap import get_bootstrapper
from papilio.core.config import get_settings
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

from src.bootstrap.outbox import metadata as outbox_metadata

discovery = get_bootstrapper()
discovery.boot_sqlmodels()
if "src.apps.core" in discovery.base_pkgs:
    import_module("src.downloads.db")
metadata = [SQLModel.metadata, outbox_metadata]
database = get_settings().db
if database is None:
    raise ValueError("Database settings are required")


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()


async def online(dsn: str) -> None:
    engine = create_async_engine(dsn, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


url = context.config.get_main_option("sqlalchemy.url") or database.dsn
if context.is_offline_mode():
    context.configure(
        url=url,
        target_metadata=metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    run(online(url))
