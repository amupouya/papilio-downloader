from asyncio import sleep, timeout
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from json import loads
from os import environ
from pathlib import Path

import nats
import pytest
from dishka import Provider, Scope, provide
from papilio.infra.db.transaction import active_transaction

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.domain.results.selections import (
    SelectedAsset,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.config import BrokerConfig
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDownloaderMedia,
)
from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.dtos.storage import (
    StorageConfigWrite,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.bootstrap.api import create_api_app
from src.bootstrap.events import create_events_app
from src.bootstrap.relay import create_relay_app
from src.settings.config import DownloaderSettings, NatsConfig
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset, MediaBody

pytestmark = pytest.mark.integration


async def test_jetstream_stores_one_owned_job_even_on_duplicate_delivery(
    pg: DownloaderSettings, tmp_path: Path
) -> None:
    server = environ.get("PAPILIO_TEST_NATS_URL")
    if not server:
        pytest.skip(
            "Set PAPILIO_TEST_NATS_URL to an isolated JetStream server"
        )
    pg.nats = NatsConfig(servers=[server])
    pg.storage.path = str(tmp_path / "objects")
    pg.storage.temp_dir = str(tmp_path / "staging")
    source_url = "https://www.instagram.com/p/abc123/"
    seen: list[str] = []

    class Selection:
        async def prepare(
            self, target: LinkTarget
        ) -> AsyncGenerator[SelectedAsset]:
            assert active_transaction() is None
            assert target.url == source_url
            for i in range(1, 4):
                yield SelectedAsset(
                    MediaAsset(
                        f"https://cdninstagram.com/{i}.jpg",
                        MediaKind.PHOTO,
                        "jpg",
                    )
                )

    def payload(url: str) -> bytes:
        return bytes(tmp_path) + url.encode()

    class Media:
        @asynccontextmanager
        async def open(self, asset: MediaAsset) -> AsyncGenerator[MediaBody]:
            assert active_transaction() is None
            seen.append(asset.url)
            original = payload(asset.url)

            async def chunks() -> AsyncIterator[bytes]:
                yield (
                    original
                    if not asset.url.endswith("/2.jpg")
                    else original[:1]
                )

            yield MediaBody(len(original), chunks())

    class FixtureProviders(Provider):
        selection = provide(
            Selection,
            provides=IDownloadPreparation,
            scope=Scope.APP,
            override=True,
        )
        media = provide(
            Media, provides=IDownloaderMedia, scope=Scope.APP, override=True
        )

    async with await nats.connect(server) as connection:
        jetstream = connection.jetstream()
        producer = create_api_app(pg)
        async with (
            producer.router.lifespan_context(producer),
            producer.state.dishka_container() as request,
        ):
            container = producer.state.dishka_container
            async with container() as scope:
                profiles = await scope.get(IUserStart)
                owner = await profiles.register(
                    BotUserStart(telegram_user_id=67531619, first_name="Owner")
                )
                other = await profiles.register(
                    BotUserStart(telegram_user_id=67531620, first_name="Other")
                )
                configs = await scope.get(IStorageConfigService)
                await configs.save(
                    StorageConfigWrite(backend=StorageBackend.LOCAL)
                )
            handler = await request.get(IDownloadJobAdmission)
            download_id = await handler.submit(
                DownloadRequest(profile_id=owner.id, url=source_url)
            )
            assert 10**9 <= download_id < 10**10
            current = await request.get(IDownloadJobStatus)
            ready = await current.find_owned(owner.id, download_id)
            assert ready is not None and ready.status is DownloadStatus.READY
            assert await current.find_owned(other.id, download_id) is None
            assert not await handler.enqueue_ready(other.id, download_id)
            assert await handler.enqueue_ready(owner.id, download_id)
        relay = create_relay_app(pg)
        worker = create_events_app(pg, providers=(FixtureProviders(),))
        await relay.start()
        try:
            async with timeout(8):
                while True:
                    info = await jetstream.stream_info(
                        BrokerConfig.stream.name
                    )
                    if info.state.messages >= 2:
                        break
                    await sleep(0.04)
            message = await jetstream.get_last_msg(
                BrokerConfig.stream.name, BrokerConfig.ready_subject
            )
            assert loads(message.data or b"{}") == {"download_id": download_id}
            await worker.start()
            async with timeout(8):
                while True:
                    async with worker.container() as request:
                        status = await request.get(IDownloadJobStatus)
                        completed = await status.find_owned(
                            owner.id, download_id
                        )
                    info = await jetstream.consumer_info(
                        BrokerConfig.stream.name, BrokerConfig.durable
                    )
                    if (
                        completed is not None
                        and completed.status is DownloadStatus.PARTIAL
                        and info.num_pending == info.num_ack_pending == 0
                    ):
                        break
                    await sleep(0.04)
            assert len(seen) == 3
            assert completed.items[1] == {
                "position": 2,
                "reason": "incomplete_media",
            }
            assert [item["position"] for item in completed.items] == [1, 2, 3]
            storage = await worker.container.get(IFileDownload)
            for item in (completed.items[0], completed.items[2]):
                file_id = item.get("file_id")
                assert file_id is not None
                async with storage.open(file_id) as restored:
                    original = b"".join(
                        [block async for block in restored.source]
                    )
                    assert original == payload(seen[item["position"] - 1])
        finally:
            await worker.stop()
            await relay.stop()
