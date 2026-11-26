from asyncio import Event, sleep, timeout
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from os import environ
from pathlib import Path

import pytest
from dishka import Provider, Scope, provide
from faststream.nats import NatsBroker
from papilio.core.config import RedisConfig

from src.apps.core.downloader.download.app.interfaces.handoff import (
    IFileHandoff,
)
from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.domain.results.selections import (
    SelectedAsset,
)
from src.apps.core.downloader.download.infra.broker.handoff import (
    NatsFileHandoff,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDownloaderMedia,
)
from src.apps.core.downloader.process.app.interfaces.queries import (
    IProcessQueries,
)
from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.dtos.storage import (
    StorageConfigWrite,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.bootstrap.api import create_api_app
from src.bootstrap.events import create_events_app
from src.bootstrap.relay import create_relay_app
from src.settings.config import DownloaderSettings, NatsConfig
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset, MediaBody

pytestmark = pytest.mark.integration


async def test_progress_is_visible_before_source_eof(
    pg: DownloaderSettings, tmp_path: Path
) -> None:
    nats_url = environ.get("PAPILIO_TEST_NATS_URL")
    redis_url = environ.get("PAPILIO_TEST_REDIS_URL")
    if not nats_url or not redis_url:
        pytest.skip("Requires isolated JetStream and Redis services")
    pg.nats = NatsConfig(servers=[nats_url])
    pg.redis = RedisConfig(
        url=redis_url,
        max_connections=4,
        socket_timeout=1,
        socket_connect_timeout=1,
        health_check_interval=0,
    )
    pg.storage.path = str(tmp_path / "files")
    pg.storage.temp_dir = str(tmp_path / "staging")
    release_source = Event()
    first = b"source-a" * 10_000
    last = b"source-b" * 20_000
    asset = MediaAsset(
        "https://cdninstagram.com/1.jpg", MediaKind.PHOTO, "jpg"
    )

    class Selection:
        async def prepare(
            self, target: LinkTarget
        ) -> AsyncGenerator[SelectedAsset]:
            yield SelectedAsset(asset)

    class Media:
        @asynccontextmanager
        async def open(self, asset: MediaAsset) -> AsyncGenerator[MediaBody]:
            async def chunks() -> AsyncIterator[bytes]:
                yield first
                await release_source.wait()
                yield last

            yield MediaBody(len(first) + len(last), chunks())

    async with NatsBroker(nats_url) as source_broker:

        class Fixtures(Provider):
            selection = provide(
                Selection,
                provides=IDownloadPreparation,
                scope=Scope.APP,
                override=True,
            )
            media = provide(
                Media,
                provides=IDownloaderMedia,
                scope=Scope.APP,
                override=True,
            )

            @provide(scope=Scope.APP, override=True)
            def handoff(self) -> IFileHandoff:
                return NatsFileHandoff(source_broker)

        api = create_api_app(pg)
        relay = create_relay_app(pg)
        worker = create_events_app(pg, providers=(Fixtures(),))
        async with api.router.lifespan_context(api):
            container = api.state.dishka_container
            async with container() as scope:
                profiles = await scope.get(IUserStart)
                user = await profiles.register(
                    BotUserStart(telegram_user_id=67530197, first_name="Live")
                )
                storage = await scope.get(IStorageConfigService)
                await storage.save(
                    StorageConfigWrite(backend=StorageBackend.LOCAL)
                )
                jobs = await scope.get(IDownloadJobAdmission)
                download_id = await jobs.submit(
                    DownloadRequest(
                        profile_id=user.id,
                        url="https://www.instagram.com/p/abc123/",
                    )
                )
            await relay.start()
            try:
                await worker.start()
                async with timeout(8):
                    while True:
                        async with container() as scope:
                            reader = await scope.get(IProcessQueries)
                            admin = await reader.admin(user.id, download_id)
                            user_view = await reader.public(
                                user.id, download_id
                            )
                        sample = admin.progress
                        if sample is not None and sample.uploaded_bytes > 0:
                            break
                        await sleep(0.05)
                    assert (
                        admin.status
                        is user_view.status
                        is DownloadStatus.RUNNING
                    )
                    assert (
                        sample.received_bytes
                        == sample.uploaded_bytes
                        == len(first)
                    )
                    assert sample.total_bytes == len(first) + len(last)
                    assert user_view.position == 1
                    assert admin.complete_in == user_view.complete_in
                    assert (
                        user_view.complete_in is not None
                        and user_view.complete_in > 0
                    )
                    assert not list((tmp_path / "files").glob("*/*"))
                    release_source.set()
                    while True:
                        async with container() as scope:
                            reader = await scope.get(IProcessQueries)
                            user_view = await reader.public(
                                user.id, download_id
                            )
                        if user_view.status is DownloadStatus.STORED:
                            break
                        await sleep(0.05)
                    assert user_view.complete_in == 0
            finally:
                release_source.set()
                await worker.stop()
                await relay.stop()
