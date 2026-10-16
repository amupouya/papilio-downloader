import asyncio
import hashlib
import io
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from botocore.response import StreamingBody

from src.config.settings import Runtime
from src.modules.downloads.app.cached import CachedDownloads
from src.modules.downloads.domain.records import JobRecord, PlaylistInput
from src.modules.storage.app.restore import ArtifactRestore
from src.modules.storage.domain.collections import ArchiveReceipt, StoredObject
from src.modules.storage.infra.content_objects import ContentAddressedObjects


def receipt(contents):
    return ArchiveReceipt(
        str(uuid4()),
        str(uuid4()),
        tuple(
            StoredObject(
                f"sha256/{(h := hashlib.sha256(x).hexdigest())[:2]}/{h}",
                h,
                len(x),
            )
            for x in contents
        ),
    )


@pytest.mark.parametrize("failure", [None, "corrupt", "cancel"])
def test_streamed_restore_checks_integrity_and_removes_partial_files(
    tmp_path, failure
):
    data = (b"first-track", b"second-track")
    value = receipt(data)
    blobs = {x.key: b for x, b in zip(value.objects, data)}

    class Client:
        def get_object(self, *, Bucket, Key):
            blob = blobs[Key]
            if failure == "corrupt" and Key == value.objects[-1].key:
                blob = b"x" * len(blob)
            return {
                "ContentLength": len(blob),
                "Body": StreamingBody(io.BytesIO(blob), len(blob)),
            }

    objects = ContentAddressedObjects(
        Runtime(service_key="x" * 32, artifact_root=tmp_path),
        SimpleNamespace(bucket="test"),
    )
    objects._client = Client()
    job, token = str(uuid4()), str(uuid4())
    folder = tmp_path / f"{job}-{token}.items"
    if failure:
        with pytest.raises(
            ValueError,
            match="cancelled"
            if failure == "cancel"
            else "storage_integrity_conflict",
        ):
            objects.restore(
                value, job, token, True, lambda _: failure != "cancel"
            )
        assert not folder.exists()
    else:
        objects.restore(value, job, token, True, lambda _: True)
        assert (
            tuple((folder / f"{i}.dat").read_bytes() for i in range(2)) == data
        )


async def test_restore_io_off_loop_and_progress_on_owning_loop():
    loop = asyncio.get_running_loop()
    ticks = []

    async def progress(size):
        assert asyncio.get_running_loop() is loop
        ticks.append(size)
        return True

    class Objects:
        enabled = True

        def restore(self, manifest, id, token, collection, checkpoint):
            time.sleep(0.04)
            assert checkpoint(3)

    usecase = ArtifactRestore(None, Objects(), Runtime(service_key="x" * 32))
    usecase._manifest = AsyncMock(return_value=receipt((b"abc",)))
    task = asyncio.create_task(
        usecase.restore("old", "new", "attempt", (3,), False, progress)
    )
    await asyncio.sleep(0.01)
    assert not task.done()
    assert await task
    assert ticks == [3]


async def test_archive_shape_mismatch_never_writes_files():
    objects = SimpleNamespace(enabled=True, restore=AsyncMock())
    usecase = ArtifactRestore(None, objects, Runtime(service_key="x" * 32))
    usecase._manifest = AsyncMock(return_value=receipt((b"abc",)))
    assert not await usecase.restore(
        "old", "new", "attempt", (9,), False, AsyncMock()
    )
    objects.restore.assert_not_called()


async def test_cache_rejects_other_owner_changed_order_and_unknown_sends():
    playlist = PlaylistInput(
        "p", "title", 1, ("https://one.test/a", "https://two.test/b")
    )
    base = dict(
        url=playlist.urls[0],
        status="completed",
        receipt=1,
        token="t",
        playlist=playlist,
    )
    jobs = SimpleNamespace(
        cache_candidates=AsyncMock(
            return_value=[
                JobRecord("foreign", 2, **base),
                JobRecord(
                    "old-order",
                    1,
                    **{
                        **base,
                        "playlist": PlaylistInput(
                            "p", "t", 0, tuple(reversed(playlist.urls))
                        ),
                    },
                ),
                JobRecord("unknown", 1, **{**base, "receipt": None}),
            ]
        )
    )
    items = SimpleNamespace(by_job=AsyncMock(return_value=()))
    cache = CachedDownloads(
        jobs, items, AsyncMock(), Runtime(service_key="x" * 32)
    )
    result = await CachedDownloads._candidates.__wrapped__(
        cache, 1, playlist.urls[0], playlist
    )
    assert not result
    items.by_job.assert_not_called()


async def test_cache_hit_restores_single_media_and_miss_falls_through():
    restore = SimpleNamespace(restore=AsyncMock(return_value=True))
    cache = CachedDownloads(None, None, restore, Runtime(service_key="x" * 32))
    job = JobRecord(
        "old",
        1,
        "https://example.com/a",
        "completed",
        bytes=3,
        filename="track.mp3",
        token="old-attempt",
        receipt=7,
    )
    cache._candidates = AsyncMock(return_value=[(job, ())])
    progress = AsyncMock(return_value=True)
    file, members = await cache.get(1, "new", "new-attempt", job.url, progress)
    assert file.filename == "track.mp3" and file.bytes == 3 and not members
    restore.restore.assert_awaited_once()
    restore.restore.return_value = False
    assert await cache.get(1, "other", "attempt", job.url, progress) is None
    restore.restore.side_effect = ValueError("storage_unavailable")
    assert await cache.get(1, "other", "attempt", job.url, progress) is None


async def test_restore_cancellation_waits_for_background_io_to_stop():
    finished = []

    class Objects:
        enabled = True

        def restore(self, manifest, id, token, collection, checkpoint):
            time.sleep(0.04)
            assert not checkpoint(3)
            finished.append(True)

    usecase = ArtifactRestore(None, Objects(), Runtime(service_key="x" * 32))
    usecase._manifest = AsyncMock(return_value=receipt((b"abc",)))
    task = asyncio.create_task(
        usecase.restore(
            "old", "new", "attempt", (3,), False, AsyncMock(return_value=True)
        )
    )
    await asyncio.sleep(0.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert finished == [True]


async def test_legacy_spotify_cache_enriches_without_downloading_audio():
    from downloader_contracts.media import MediaMetadata

    restored = SimpleNamespace(restore=AsyncMock(return_value=True))
    metadata = SimpleNamespace(
        describe=AsyncMock(
            return_value=MediaMetadata(
                provider="spotify",
                title="Original catalogue title",
                facts={"cover_status": "not_provided"},
            )
        )
    )
    cache = CachedDownloads(
        None, None, restored, Runtime(service_key="x" * 32), metadata
    )
    job = JobRecord(
        "old",
        1,
        "https://open.spotify.com/track/3n3Ppam7vgaVa1iaRUc9Lp",
        "completed",
        bytes=3,
        filename="track.mp3",
        token="old-token",
        receipt=7,
    )
    cache._candidates = AsyncMock(return_value=[(job, ())])
    file, _ = await cache.get(
        1, "new", "token", job.url, AsyncMock(return_value=True)
    )
    assert file.bytes == 3 and file.media.title == "Original catalogue title"
    restored.restore.assert_awaited_once()
    metadata.describe.assert_awaited_once_with(job.url)
    enriched = JobRecord(
        "enriched",
        1,
        job.url,
        "completed",
        bytes=3,
        filename="track.mp3",
        token="old-token",
        receipt=8,
        media=file.media.model_dump(),
    )
    cache._candidates = AsyncMock(return_value=[(enriched, ())])
    await cache.get(1, "next", "token2", job.url, AsyncMock(return_value=True))
    assert metadata.describe.await_count == 1


async def test_incomplete_legacy_spotify_artwork_refreshes_once():
    from downloader_contracts.media import MediaMetadata

    metadata = SimpleNamespace(
        describe=AsyncMock(
            return_value=MediaMetadata(
                provider="spotify",
                title="Track",
                facts={"cover_status": "not_provided"},
            )
        )
    )
    restored = SimpleNamespace(restore=AsyncMock(return_value=True))
    cache = CachedDownloads(
        None, None, restored, Runtime(service_key="x" * 32), metadata
    )
    job = JobRecord(
        "legacy",
        1,
        "https://open.spotify.com/track/3n3Ppam7vgaVa1iaRUc9Lp",
        "completed",
        bytes=3,
        filename="track.mp3",
        token="old",
        receipt=7,
        media={"provider": "spotify", "title": "Track"},
    )
    cache._candidates = AsyncMock(return_value=[(job, ())])
    file, _ = await cache.get(
        1, "new", "token", job.url, AsyncMock(return_value=True)
    )
    assert (
        file.bytes == 3 and file.media.facts["cover_status"] == "not_provided"
    )
    metadata.describe.assert_awaited_once()
