from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from src.config.settings import Runtime
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.infra.extract import ExtractorProcess


async def test_spotify_retries_definite_transfer_failure_before_any_delivery():
    engine = ExtractorProcess(Runtime(service_key="x" * 32))
    engine._run = AsyncMock(
        side_effect=[
            TransferFailed("source_unavailable"),
            SourceFile(100, "Track.mp3"),
        ]
    )
    result = await engine.download(
        str(uuid4()),
        str(uuid4()),
        "https://open.spotify.com/track/" + "a" * 22,
        AsyncMock(return_value=True),
    )
    assert result.filename == "Track.mp3"
    assert engine._run.await_count == 2


@pytest.mark.parametrize(
    "code",
    [
        "cancelled",
        "unsafe_url",
        "storage_full",
        "login_required",
        "incomplete_file",
    ],
)
async def test_spotify_does_not_retry_terminal_or_security_failures(code):
    engine = ExtractorProcess(
        Runtime(service_key="x" * 32, spotify_retry_seconds=0)
    )
    engine._run = AsyncMock(side_effect=TransferFailed(code))
    with pytest.raises(TransferFailed, match=code):
        await engine.download(
            str(uuid4()),
            str(uuid4()),
            "https://open.spotify.com/track/" + "a" * 22,
            AsyncMock(return_value=True),
        )
    assert engine._run.await_count == 1


async def test_spotify_retries_are_bounded_and_leave_other_sources_unchanged():
    engine = ExtractorProcess(
        Runtime(
            service_key="x" * 32,
            spotify_retry_seconds=0,
            spotify_transfer_attempts=3,
        )
    )
    engine._run = AsyncMock(side_effect=TransferFailed("source_unavailable"))
    with pytest.raises(TransferFailed, match="source_unavailable"):
        await engine.download(
            str(uuid4()),
            str(uuid4()),
            "https://open.spotify.com/track/" + "a" * 22,
            AsyncMock(return_value=True),
        )
    assert engine._run.await_count == 3
    engine._run.reset_mock()
    with pytest.raises(TransferFailed, match="source_unavailable"):
        await engine.download(
            str(uuid4()),
            str(uuid4()),
            "https://www.youtube.com/watch?v=a",
            AsyncMock(return_value=True),
        )
    assert engine._run.await_count == 1


async def test_cancelling_spotify_retry_sleep_releases_heavy_slot():
    import asyncio

    engine = ExtractorProcess(
        Runtime(service_key="x" * 32, spotify_retry_seconds=30)
    )
    entered = asyncio.Event()

    async def run(*args, **kwargs):
        entered.set()
        raise TransferFailed("source_unavailable")

    engine._run = run
    task = asyncio.create_task(
        engine.download(
            str(uuid4()),
            str(uuid4()),
            "https://open.spotify.com/track/" + "a" * 22,
            AsyncMock(return_value=True),
        )
    )
    await asyncio.wait_for(entered.wait(), 1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    engine._run = AsyncMock(return_value=SourceFile(100, "Sample.mp4"))
    result = await asyncio.wait_for(
        engine.download(
            str(uuid4()),
            str(uuid4()),
            "https://www.youtube.com/watch?v=a",
            AsyncMock(return_value=True),
        ),
        1,
    )
    assert result.bytes == 100
