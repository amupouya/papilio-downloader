from asyncio import Event, timeout
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing, asynccontextmanager
from hashlib import sha256
from pathlib import Path

import pytest
from dishka import Provider, Scope, provide

from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadFileStorage,
)
from src.apps.core.downloader.download.domain.results.files import (
    DownloadFailed,
    DownloadStored,
)
from src.apps.core.downloader.download.domain.results.selections import (
    BorrowedFile,
    DownloadFile,
    SelectedAsset,
)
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
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset, MediaBody

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("broken", [False, True])
async def test_stores_original_members_in_order_and_leaves_no_partial_file(
    pg: DownloaderSettings, tmp_path: Path, broken: bool
) -> None:
    pg.storage.path = str(tmp_path / "objects")
    pg.storage.temp_dir = str(tmp_path / "staging")
    assets = tuple(
        MediaAsset(
            f"https://cdninstagram.com/{i}.jpg",
            MediaKind.PHOTO,
            "jpg",
            title=f"photo/{i}\n",
        )
        for i in range(1, 4 if broken else 2)
    )
    originals = {
        a.url: (bytes(tmp_path) + a.url.encode()) * 2000 for a in assets
    }
    opened: list[str] = []
    closed: list[str] = []
    second_started = Event()
    if broken:
        originals[assets[2].url] = originals[assets[0].url]

    class Selection:
        async def prepare(
            self, target: LinkTarget
        ) -> AsyncGenerator[SelectedAsset]:
            assert target.identity == "abc123"
            for asset in assets:
                yield SelectedAsset(asset)

    class Media:
        @asynccontextmanager
        async def open(self, asset: MediaAsset) -> AsyncGenerator[MediaBody]:
            opened.append(asset.url)
            payload = originals[asset.url]
            if broken and asset is assets[1]:
                second_started.set()

            async def chunks() -> AsyncIterator[bytes]:
                if broken and asset is assets[0]:
                    async with timeout(1):
                        await second_started.wait()
                yield b""
                yield payload[:5] if broken and asset is assets[1] else payload

            try:
                yield MediaBody(len(payload), chunks())
            finally:
                closed.append(asset.url)

    class Fixtures(Provider):
        selection = provide(
            Selection,
            provides=IDownloadPreparation,
            scope=Scope.APP,
            override=True,
        )
        media = provide(
            Media, provides=IDownloaderMedia, scope=Scope.APP, override=True
        )

    app = create_api_app(pg, providers=(Fixtures(),))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        async with container() as scope:
            configs = await scope.get(IStorageConfigService)
            await configs.save(
                StorageConfigWrite(backend=StorageBackend.LOCAL)
            )
        pipeline = await container.get(IDownload)
        stored = await container.get(IFileDownload)
        url = "https://www.instagram.com/p/abc123/"
        results = [item async for item in pipeline.store(url)]
        assert [r.position for r in results] == list(range(1, len(assets) + 1))
        assert sorted(opened) == sorted(closed) == sorted(originals)
        file_ids: set[int] = set()
        for result, asset in zip(results, assets, strict=True):
            if broken and result.position == 2:
                assert result == DownloadFailed(2, "incomplete_media")
                continue
            assert result.kind == "stored"
            file_ids.add(result.file_id)
            original = originals[asset.url]
            assert result.size_bytes == len(original)
            async with stored.open(result.file_id) as restored:
                metadata = restored.metadata
                raw = Path(metadata.storage_key).read_bytes()
                assert raw != original
                assert sha256(raw).hexdigest() == metadata.sha256
                assert metadata.original_name == f"photo {result.position}.jpg"
                assert metadata.mime_type == "image/jpeg"
                assert (
                    b"".join([block async for block in restored.source])
                    == original
                )
        assert len(file_ids) == len(assets) - int(broken)
    assert len(list((tmp_path / "objects").glob("*/*"))) == 1
    assert not list((tmp_path / "staging").iterdir())


async def test_download_window_is_bounded_and_cancels_on_close(
    settings: DownloaderSettings,
) -> None:
    started: list[int] = []
    cancelled: set[int] = set()
    window_started = Event()
    stay_open = Event()
    asset = MediaAsset("https://cdn.example/file.jpg", MediaKind.PHOTO, "jpg")

    class Selection:
        async def prepare(
            self, target: LinkTarget
        ) -> AsyncGenerator[SelectedAsset]:
            for _ in range(9):
                yield SelectedAsset(asset)

    class Transfers:
        async def store(
            self, position: int, file: DownloadFile
        ) -> DownloadStored:
            started.append(position)
            if position == 4:
                window_started.set()
            if position == 1:
                await window_started.wait()
                return DownloadStored(position, position, 1)
            try:
                await stay_open.wait()
            finally:
                cancelled.add(position)
            raise AssertionError("Pending transfer should have been cancelled")

    class Fixtures(Provider):
        scope = Scope.APP
        selection = provide(
            Selection, provides=IDownloadPreparation, override=True
        )
        transfers = provide(
            Transfers, provides=IDownloadFileStorage, override=True
        )

    app = create_api_app(settings, providers=(Fixtures(),))
    async with app.router.lifespan_context(app):
        pipeline = await app.state.dishka_container.get(IDownload)
        async with aclosing(
            pipeline.store("https://www.instagram.com/p/abc123/")
        ) as results:
            async with timeout(1):
                assert await anext(results) == DownloadStored(1, 1, 1)
            assert started == [1, 2, 3, 4]
    assert cancelled == {2, 3, 4}


async def test_borrowed_file_is_consumed_before_selecting_another(
    settings: DownloaderSettings,
) -> None:
    asset = MediaAsset("https://cdn.example/file.jpg", MediaKind.PHOTO, "jpg")
    events: list[str] = []

    async def chunks() -> AsyncIterator[bytes]:
        assert events[-1] == "borrowed-open"
        yield b"payload"

    class Selection:
        async def prepare(
            self, target: LinkTarget
        ) -> AsyncGenerator[SelectedAsset | BorrowedFile]:
            yield SelectedAsset(asset)
            events.append("borrowed-open")
            try:
                yield BorrowedFile(
                    "file.jpg", "image/jpeg", MediaBody(7, chunks())
                )
            finally:
                events.append("borrowed-closed")
            yield SelectedAsset(asset)

    class Transfers:
        async def store(
            self, position: int, file: DownloadFile
        ) -> DownloadStored:
            if file.kind == "borrowed":
                assert (
                    b"".join([chunk async for chunk in file.body.chunks])
                    == b"payload"
                )
                events.append("borrowed-transferred")
            return DownloadStored(position, position, 7)

    class Fixtures(Provider):
        scope = Scope.APP
        selection = provide(
            Selection, provides=IDownloadPreparation, override=True
        )
        transfers = provide(
            Transfers, provides=IDownloadFileStorage, override=True
        )

    app = create_api_app(settings, providers=(Fixtures(),))
    async with app.router.lifespan_context(app):
        pipeline = await app.state.dishka_container.get(IDownload)
        results = [
            item async for item in pipeline.store("https://files.example.org/")
        ]
    assert events == [
        "borrowed-open",
        "borrowed-transferred",
        "borrowed-closed",
    ]
    assert [item.position for item in results] == [1, 2, 3]
