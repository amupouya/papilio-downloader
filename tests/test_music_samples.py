import asyncio
from types import SimpleNamespace

import pytest

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.music_samples import TelegramMusicSamples


async def test_telegram_sample_lease_removes_the_private_file_after_use():
    async def download(file_id, destination, timeout):
        await asyncio.to_thread(destination.write_bytes, b"sample")

    samples = TelegramMusicSamples(SimpleNamespace(download=download))
    async with samples.file("telegram-file", 6) as path:
        assert path.read_bytes() == b"sample"
        directory = path.parent
    assert not directory.exists()


async def test_sample_actual_size_is_checked_and_partial_download_is_removed():
    downloaded = []

    async def download(file_id, destination, timeout):
        downloaded.append(destination)
        await asyncio.to_thread(destination.write_bytes, b"oversize")

    samples = TelegramMusicSamples(
        SimpleNamespace(download=download), max_bytes=4
    )
    with pytest.raises(
        DownloadRequestFailed, match="recognition_sample_too_large"
    ):
        async with samples.file("telegram-file", 4):
            pytest.fail("Oversize sample must not reach the backend")
    assert not downloaded[0].parent.exists()


async def test_cancelled_sample_download_releases_disk_and_upload_slot():
    entered = asyncio.Event()
    downloaded = []

    async def download(file_id, destination, timeout):
        downloaded.append(destination)
        await asyncio.to_thread(destination.write_bytes, b"partial")
        entered.set()
        await asyncio.Event().wait()

    samples = TelegramMusicSamples(SimpleNamespace(download=download))

    async def work():
        async with samples.file("telegram-file", 7):
            pytest.fail("Cancelled sample must not reach the backend")

    task = asyncio.create_task(work())
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert not downloaded[0].parent.exists()
    assert not samples.slots.locked()
