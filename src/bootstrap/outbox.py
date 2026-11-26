"""Bind event declarations to the native PostgreSQL outbox tables."""

from faststream_outbox import OutboxBroker, make_dlq_table, make_outbox_table
from papilio.core.config import Settings
from papilio_tasks.apps.outbox import Outbox
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncEngine

metadata = MetaData()
pending = make_outbox_table(metadata, table_name="event_outbox")
dead_letters = make_dlq_table(metadata, table_name="event_outbox_dlq")


def create_outbox(
    settings: Settings, *, engine: AsyncEngine | None = None
) -> Outbox:
    """Compose native bindings without opening a database connection."""
    return Outbox(
        OutboxBroker(engine, outbox_table=pending, dlq_table=dead_letters),
        modules=settings.app.modules,
    )
