from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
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
from src.apps.core.downloader.download.domain.results.files import (
    DownloadFailed,
)
from src.apps.core.downloader.download.domain.results.selections import (
    BorrowedFile,
    SelectedAsset,
    UnavailableAsset,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.media.streams.app.interfaces.downloads import (
    IMediaStreams,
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


@pytest.mark.parametrize(
    ("scenario", "failure"),
    [
        ("single", None),
        ("incomplete", "incomplete_media"),
        ("unavailable", "source_unavailable"),
        ("borrowed", None),
    ],
)
async def test_stores_original_members_in_order_and_leaves_no_partial_file(
    pg: DownloaderSettings, tmp_path: Path, scenario: str, failure: str | None
) -> None:
    borrowed = scenario == "borrowed"
    pg.storage.path = str(tmp_path / "objects")
    pg.storage.temp_dir = str(tmp_path / "staging")
    assets = tuple(
        MediaAsset(
            f"https://cdninstagram.com/{i}.jpg",
            MediaKind.PHOTO,
            "jpg",
            title=f"photo/{i}\n",
        )
        for i in range(1, 4 if failure else 2)
    )
    originals = {
        a.url: (bytes(tmp_path) + a.url.encode()) * 2000 for a in assets
    }
    opened: list[str] = []
    closed: list[str] = []
    borrow: list[str] = []

    async def borrowed_chunks() -> AsyncIterator[bytes]:
        assert borrow == ["open"]
        borrow.append("read")
        yield originals[assets[0].url]

    class Selection:
        async def prepare(
            self, target: LinkTarget
        ) -> AsyncGenerator[SelectedAsset | BorrowedFile | UnavailableAsset]:
            assert target.identity == "abc123"
            if borrowed:
                borrow.append("open")
                try:
                    yield BorrowedFile(
                        "photo 1.jpg",
                        "image/jpeg",
                        MediaBody(
                            len(originals[assets[0].url]), borrowed_chunks()
                        ),
                    )
                finally:
                    borrow.append("close")
                return
            for asset in assets:
                if scenario == "unavailable" and asset is assets[1]:
                    yield UnavailableAsset("source_unavailable")
                else:
                    yield SelectedAsset(asset)

    class Media:
        @asynccontextmanager
        async def open(self, asset: MediaAsset) -> AsyncGenerator[MediaBody]:
            assert not borrowed
            opened.append(asset.url)
            payload = originals[asset.url]

            async def chunks() -> AsyncIterator[bytes]:
                yield b""
                truncated = scenario == "incomplete" and asset is assets[1]
                yield payload[:5] if truncated else payload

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
            Media, provides=IMediaStreams, scope=Scope.APP, override=True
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
        links = await container.get(ILinkInspectionService)
        target = await links.resolve_final(url)
        results = [item async for item in pipeline.store(target)]
        assert [r.position for r in results] == list(range(1, len(assets) + 1))
        expected = [] if borrowed else list(originals)
        if scenario == "unavailable":
            expected.remove(assets[1].url)
        assert opened == closed == expected
        assert borrow == (["open", "read", "close"] if borrowed else [])
        for result, asset in zip(results, assets, strict=True):
            if failure is not None and result.position == 2:
                assert result == DownloadFailed(2, failure)
                continue
            assert result.kind == "stored"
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
    files = len(list((tmp_path / "objects").glob("*/*")))
    assert files == len(assets) - int(failure is not None)
    assert not list((tmp_path / "staging").iterdir())
