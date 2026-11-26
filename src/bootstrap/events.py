"""Compose separate native NATS producer and download worker roles."""

from dishka import Provider
from faststream.nats import NatsBroker as NativeNatsBroker
from papilio.core.bootstrap import Bootstrapper
from papilio.providers.base import CoreProvider
from papilio_tasks.apps.events.application import Application, create_app
from papilio_tasks.apps.events.registry.jetstream import JetRegistrar
from papilio_tasks.infra.faststream.brokers.backends.nats import NatsBroker

from src.apps.core.downloader.download.infra.broker.transfers import (
    upload_ready,
)
from src.bootstrap.providers.infrastructure import infrastructure_providers
from src.settings.config import DownloaderSettings


def create_events_producer(settings: DownloaderSettings) -> Application:
    """Compose the native producer for forwarding stored events."""
    return create_app(
        registrar=JetRegistrar(NatsBroker(_broker(settings))),
        publishers=settings.app.modules,
    )


def create_events_app(
    settings: DownloaderSettings, *, providers: tuple[Provider, ...] = ()
) -> Application:
    """Compose the downloader's native JetStream worker without starting it."""
    discovery = Bootstrapper(
        settings.app.modules, tables_path=settings.app.tables_path
    )
    broker = _broker(settings)
    return create_app(
        registrar=JetRegistrar(NatsBroker(broker)),
        publishers=(upload_ready,),
        providers=[
            CoreProvider(settings),
            *infrastructure_providers(settings, broker=broker),
            *discovery.boot_providers(),
            *providers,
        ],
        subscribers=settings.app.modules,
    )


def _broker(settings: DownloaderSettings) -> NativeNatsBroker:
    nats = settings.nats
    if nats is None:
        raise ValueError("Configure nats.servers to start the event worker")
    native = NativeNatsBroker(
        nats.servers,
        # nats-py passes this value to asyncio.wait_for as seconds.
        connect_timeout=nats.connect_timeout,  # pyright: ignore[reportArgumentType]
    )
    return native
