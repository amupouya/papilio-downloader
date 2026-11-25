"""Compose the NATS producer without registering download consumers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dishka import Provider
from faststream.nats import NatsBroker as NativeNatsBroker
from papilio.core.bootstrap import Bootstrapper
from papilio.providers.base import CoreProvider
from papilio_tasks.apps.events.application import Application, create_app
from papilio_tasks.apps.events.registry.jetstream import JetRegistrar
from papilio_tasks.infra.faststream.brokers.backends.nats import NatsBroker

from src.bootstrap.providers.infrastructure import infrastructure_providers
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

    producer = create_app(
        registrar=_registrar(settings),
        publishers=settings.app.modules,
    )
    try:
        # Native startup declares streams even when there are no subscribers.
        await producer.start()
        yield
    finally:
        await producer.stop()


def create_events_app(
    settings: DownloaderSettings, *, providers: tuple[Provider, ...] = ()
) -> Application:
    """Compose the downloader's native JetStream worker without starting it."""
    discovery = Bootstrapper(
        settings.app.modules, tables_path=settings.app.tables_path
    )
    return create_app(
        registrar=_registrar(settings),
        providers=[
            CoreProvider(settings),
            *infrastructure_providers(settings),
            *discovery.boot_providers(),
            *providers,
        ],
        publishers=settings.app.modules,
        subscribers=settings.app.modules,
    )


def _registrar(settings: DownloaderSettings) -> JetRegistrar:
    nats = settings.nats
    if nats is None:
        raise ValueError("Configure nats.servers to start the event worker")
    native = NativeNatsBroker(
        nats.servers,
        # nats-py passes this value to asyncio.wait_for as seconds.
        connect_timeout=nats.connect_timeout,  # pyright: ignore[reportArgumentType]
    )
    return JetRegistrar(NatsBroker(native))
