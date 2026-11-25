"""Compose the NATS producer without registering download consumers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from faststream.nats import NatsBroker as NativeNatsBroker
from papilio_tasks.apps.events.application import create_app
from papilio_tasks.apps.events.registry.jetstream import JetRegistrar
from papilio_tasks.infra.faststream.brokers.backends.nats import NatsBroker

from src.settings.config import DownloaderSettings


@asynccontextmanager
async def events_producer(settings: DownloaderSettings) -> AsyncIterator[None]:
    """Start the configured publisher-only native broker application.

    Args:
        settings: Application roots and the existing NATS settings.
    Yields:
        Once the native producer is available, or immediately without NATS.
    """
    nats = settings.nats
    if nats is None:
        yield
        return

    native = NativeNatsBroker(
        nats.servers,
        # nats-py passes this value to asyncio.wait_for as seconds.
        connect_timeout=nats.connect_timeout,  # pyright: ignore[reportArgumentType]
    )
    producer = create_app(
        registrar=JetRegistrar(NatsBroker(native)),
        publishers=settings.app.modules,
    )
    try:
        # Native startup declares streams even when there are no subscribers.
        await producer.start()
        yield
    finally:
        await producer.stop()
