from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from json import loads
from os import environ

import nats
import pytest
from dishka import Provider, Scope, provide

from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.apps.core.downloader.links.app.interfaces.services import (
    ILinkResolution,
)
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.infra.broker.config import BrokerConfig
from src.bootstrap.api import create_api_app
from src.bootstrap.events import create_events_producer
from src.settings.config import DownloaderSettings, NatsConfig
from src.shared.enums.channels import DownloadChannel

pytestmark = pytest.mark.integration


@asynccontextmanager
async def direct_events(settings: DownloaderSettings) -> AsyncGenerator[None]:
    producer = create_events_producer(settings)
    try:
        await producer.start()
        yield
    finally:
        await producer.stop()


async def test_link_resolution_publishes_only_the_resolved_target(
    settings: DownloaderSettings,
) -> None:
    server = environ.get("PAPILIO_TEST_NATS_URL")
    if not server:
        pytest.skip(
            "Set PAPILIO_TEST_NATS_URL to an isolated JetStream server"
        )
    settings.nats = NatsConfig(servers=[server], connect_timeout=0.5)

    class RedirectFixture:
        async def location(self, url: str) -> str:
            return {
                "https://t.co/post": "https://www.instagram.com/share/Published",
                "https://www.instagram.com/share/Published": "https://bit.ly/post",
                "https://bit.ly/post": "https://www.instagram.com/p/DfkkknjD6vm/",
            }[url]

    class RedirectFixtureProvider(Provider):
        redirects = provide(
            RedirectFixture,
            provides=ILinkRedirect,
            scope=Scope.APP,
            override=True,
        )

    app = create_api_app(settings, providers=(RedirectFixtureProvider(),))
    async with direct_events(settings), app.router.lifespan_context(app):
        service = await app.state.dishka_container.get(ILinkResolution)
        target = await service.resolve("https://t.co/post")
        assert target.channel is DownloadChannel.INSTAGRAM
        assert target.operation is LinkOperation.POST
        assert target.identity == "DfkkknjD6vm"

        with pytest.raises(LinkError, match="unsafe_destination"):
            await service.resolve("https://127.0.0.1/asset")

        async with await nats.connect(server) as connection:
            stream = connection.jetstream()
            event = await stream.get_last_msg(
                BrokerConfig.stream.name, BrokerConfig.resolved_subject
            )
            assert event.data is not None
            payload = loads(event.data)
            assert payload["channel"] == target.channel.value
            assert payload["operation"] == target.operation.value
            assert payload["url"] == target.url
            assert payload["identity"] == target.identity
            info = await stream.stream_info(BrokerConfig.stream.name)
            assert info.state.messages == 1
            assert info.state.consumer_count == 0
