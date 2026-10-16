import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from src.config.settings import Runtime
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.infra.extract import ExtractorProcess


@pytest.mark.parametrize(
    "second_url",
    ["https://www.youtube.com/watch?v=b", "https://vimeo.com/76979871"],
)
async def test_heavy_limit_preserves_other_sources_and_releases_on_cancel(
    second_url,
):
    engine = ExtractorProcess(Runtime(service_key="x" * 32))
    entered, release = asyncio.Event(), asyncio.Event()
    calls = []

    async def run(id, token, url, progress, **kwargs):
        calls.append(url)
        if "youtube" in url:
            entered.set()
            await release.wait()
        return SourceFile(10, "sample.mp4")

    engine._run = run

    async def download(url):
        return await engine.download(
            str(uuid4()), str(uuid4()), url, AsyncMock(return_value=True)
        )

    first = asyncio.create_task(download("https://www.youtube.com/watch?v=a"))
    await asyncio.wait_for(entered.wait(), 1)
    second = asyncio.create_task(download(second_url))
    try:
        result = await asyncio.wait_for(
            download("https://soundcloud.com/artist/track"), 1
        )
        assert result.bytes == 10
        assert len([u for u in calls if "soundcloud" not in u]) == 1
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        release.set()
        assert (await asyncio.wait_for(second, 1)).bytes == 10
        assert len([u for u in calls if "soundcloud" not in u]) == 2
    finally:
        release.set()
        for task in (first, second):
            if not task.done():
                task.cancel()
        await asyncio.gather(first, second, return_exceptions=True)
