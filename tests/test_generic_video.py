from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import SecretStr

from src.config.settings import Runtime
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import TransferFailed


@pytest.mark.parametrize(
    "url",
    [
        "https://vimeo.com/76979871",
        "https://v1.pinimg.com/videos/hls/example.m3u8",
    ],
)
async def test_video_page_uses_extractor_without_normalizing_twice(url):
    direct = AsyncMock()
    direct.download.side_effect = TransferFailed("direct_link_required")
    extractor = AsyncMock()
    extractor.download.return_value = SourceFile(1234, "Video.mp4")
    normalizer = AsyncMock()
    sources = SourceTransfers(
        direct, extractor, normalizer, Runtime(service_key=SecretStr("x" * 32))
    )
    id, token = str(uuid4()), str(uuid4())
    progress = AsyncMock(return_value=True)
    result = await sources.download(id, token, url, progress)
    assert result.filename == "Video.mp4"
    extractor.download.assert_awaited_once_with(id, token, url, progress)
    normalizer.normalize.assert_not_awaited()


@pytest.mark.parametrize(
    "error",
    [
        "unsafe_url",
        "too_large",
        "incomplete_file",
        "cancelled",
        "source_unavailable",
        "transfer_failed",
    ],
)
async def test_direct_failure_does_not_start_another_transfer(error):
    direct, extractor, normalizer = AsyncMock(), AsyncMock(), AsyncMock()
    direct.download.side_effect = TransferFailed(error)
    sources = SourceTransfers(
        direct, extractor, normalizer, Runtime(service_key=SecretStr("x" * 32))
    )
    with pytest.raises(TransferFailed, match=error):
        await sources.download(
            str(uuid4()),
            str(uuid4()),
            "https://example.org/video.mp4",
            AsyncMock(return_value=True),
        )
    extractor.download.assert_not_awaited()
    normalizer.normalize.assert_not_awaited()


@pytest.mark.parametrize(
    "url,mime",
    [
        ("https://v1.pinimg.com/video.m3u8", "application/octet-stream"),
        ("https://v1.pinimg.com/video", "application/vnd.apple.mpegurl"),
        ("https://example.org/video.mpd", "application/octet-stream"),
        ("https://example.org/video", "application/dash+xml"),
    ],
)
def test_manifests_are_extracted_instead_of_sent_as_documents(url, mime):
    from src.modules.sources.domain.media import requires_extraction

    assert requires_extraction(url, mime, "identity")
    assert not requires_extraction(
        "https://example.org/video.mp4", "video/mp4", "identity"
    )
    assert not requires_extraction(
        "https://example.org/picture.jpg", "image/jpeg", "identity"
    )
