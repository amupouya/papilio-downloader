"""Exercise page handoff against a controlled real HTTP server."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from aiohttp import web
from aiohttp.abc import ResolveResult
from aiohttp.test_utils import TestServer

from src.config.settings import Runtime
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.infra.direct import DirectTransfer, PublicResolver


@pytest.mark.parametrize(
    "status,content_type,handoff",
    [
        (200, "text/html", True),
        (403, "text/html", True),
        (403, "application/xhtml+xml", True),
        (403, "application/json", False),
        (403, "video/mp4", False),
        (401, "text/html", False),
        (404, "text/html", False),
        (429, "text/html", False),
        (500, "text/html", False),
    ],
)
async def test_page_can_use_extractor_without_retrying_other_http_failures(
    tmp_path, monkeypatch, status, content_type, handoff
):
    calls = []

    async def page(request):
        calls.append(request.path)
        return web.Response(status=status, content_type=content_type)

    app = web.Application()
    app.router.add_get("/video", page)
    async with TestServer(app) as server:

        async def resolve(self, host, port=0, family=0):
            # Route only this fixture hostname to the test server. Production
            # DNS/private-address policies are exercised separately.
            assert host == "public-download.example"
            return [
                ResolveResult(
                    hostname=host,
                    host=server.host,
                    port=server.port,
                    family=2,
                    proto=0,
                    flags=0,
                )
            ]

        monkeypatch.setattr(PublicResolver, "resolve", resolve)
        config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
        extractor, normalizer = AsyncMock(), AsyncMock()
        extractor.download.return_value = SourceFile(1234, "video.mp4")
        source = SourceTransfers(
            DirectTransfer(config), extractor, normalizer, config
        )
        job, token = str(uuid4()), str(uuid4())
        url = "http://public-download.example/video"
        progress = AsyncMock(return_value=True)
        if handoff:
            result = await source.download(job, token, url, progress)
            assert result.filename == "video.mp4" and not result.public
            extractor.download.assert_awaited_once_with(
                job, token, url, progress
            )
        else:
            with pytest.raises(TransferFailed, match="source_unavailable"):
                await source.download(job, token, url, progress)
            extractor.download.assert_not_awaited()
        normalizer.normalize.assert_not_awaited()
        assert calls == ["/video"]
        assert not list(tmp_path.iterdir())
