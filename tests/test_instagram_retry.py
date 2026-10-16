from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import SecretStr

from src.config.settings import Runtime
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.infra.extract import ExtractorProcess


async def test_instagram_recovers_transient_failure_before_delivery():
    engine = ExtractorProcess(Runtime(service_key=SecretStr("x" * 32)))
    engine._run = AsyncMock(
        side_effect=[
            TransferFailed("source_unavailable"),
            SourceFile(100, "Reel.mp4"),
        ]
    )
    result = await engine.download(
        str(uuid4()),
        str(uuid4()),
        "https://www.instagram.com/reel/example/",
        AsyncMock(return_value=True),
    )
    assert result.filename == "Reel.mp4"
    assert engine._run.await_count == 2


@pytest.mark.parametrize(
    "code",
    [
        "login_required",
        "unsafe_url",
        "cancelled",
        "storage_full",
        "incomplete_file",
    ],
)
async def test_instagram_terminal_failures_are_not_retried(code):
    engine = ExtractorProcess(Runtime(service_key=SecretStr("x" * 32)))
    engine._run = AsyncMock(side_effect=TransferFailed(code))
    with pytest.raises(TransferFailed, match=code):
        await engine.download(
            str(uuid4()),
            str(uuid4()),
            "https://www.instagram.com/stories/example/123/",
            AsyncMock(return_value=True),
        )
    assert engine._run.await_count == 1


async def test_instagram_retries_stop_at_configured_bound():
    engine = ExtractorProcess(
        Runtime(
            service_key=SecretStr("x" * 32),
            instagram_retry_seconds=0,
            instagram_transfer_attempts=2,
        )
    )
    engine._run = AsyncMock(side_effect=TransferFailed("source_unavailable"))
    with pytest.raises(TransferFailed, match="source_unavailable"):
        await engine.download(
            str(uuid4()),
            str(uuid4()),
            "https://www.instagram.com/reel/example/",
            AsyncMock(return_value=True),
        )
    assert engine._run.await_count == 2
