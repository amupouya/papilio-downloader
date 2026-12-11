"""Compose separate native NATS producer and download worker roles."""

from copy import deepcopy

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
from src.bootstrap.outbox import publisher_roots
from src.bootstrap.providers.infrastructure import infrastructure_providers
from src.downloads.queue import direct_download_ready
from src.downloads.queue_config import BrokerConfig as DownloadBrokerConfig
from src.downloads.tasks import event_router as downloads_router
from src.settings.config import DownloaderSettings


def create_download_producer(
    broker: NativeNatsBroker,
) -> Application:
    """Bind the no-ACK sender and declare the stream that captures it."""
    broker.publisher(
        subject=DownloadBrokerConfig.ready_subject,
        stream=deepcopy(DownloadBrokerConfig.stream),
    )
    producer = create_app(
        registrar=JetRegistrar(NatsBroker(broker)),
        publishers=(direct_download_ready,),
    )
    return producer


def create_events_producer(settings: DownloaderSettings) -> Application:
    """Compose the native producer for forwarding stored events."""
    return create_app(
        registrar=JetRegistrar(NatsBroker(create_nats_broker(settings))),
        publishers=publisher_roots(settings),
    )


def create_events_app(
    settings: DownloaderSettings, *, providers: tuple[Provider, ...] = ()
) -> Application:
    """Compose the downloader's native JetStream worker without starting it."""
    discovery = Bootstrapper(
        settings.app.modules, tables_path=settings.app.tables_path
    )
    broker = create_nats_broker(settings)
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
        routers=(downloads_router,)
        if "src.apps.core" in settings.app.modules
        else (),
    )


def create_nats_broker(settings: DownloaderSettings) -> NativeNatsBroker:
    """Construct a native NATS broker from application settings."""
    nats = settings.nats
    if nats is None:
        raise ValueError("Configure nats.servers to start the event worker")
    native = NativeNatsBroker(
        nats.servers,
        # nats-py passes this value to asyncio.wait_for as seconds.
        connect_timeout=nats.connect_timeout,  # pyright: ignore[reportArgumentType]
    )
    return native
