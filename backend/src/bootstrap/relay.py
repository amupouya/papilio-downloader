"""Compose the native relay that forwards committed events to NATS."""

from papilio_tasks.apps.outbox.application import RelayApplication
from sqlalchemy.ext.asyncio import create_async_engine

from src.bootstrap.events import create_events_producer
from src.bootstrap.outbox import create_outbox
from src.settings.config import DownloaderSettings


def create_relay_app(settings: DownloaderSettings) -> RelayApplication:
    """Create an unstarted native relay and own its database engine."""
    database = settings.db
    if database is None:
        raise ValueError("Configure db.dsn to start the outbox relay")
    producer = create_events_producer(settings)
    engine = create_async_engine(
        database.dsn,
        pool_size=database.pool_size,
        max_overflow=database.max_overflow,
        pool_timeout=database.pool_timeout,
        pool_recycle=database.pool_recycle,
    )
    outbox = create_outbox(settings, engine=engine)
    app = outbox.create_relay(producers=[producer])
    # A bare connection does not declare JetStream streams.
    app.on_startup(producer.start)
    app.after_shutdown(engine.dispose)
    return app
