"""Private metadata transport has bounded replies and typed failures."""

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from downloader_contracts.search import SourceSearchPage
from src.config.settings import Runtime
from src.modules.sources.infra.search_http import (
    SearchEngineClient,
    SearchGateway,
)


class Metadata:
    def __init__(self):
        self.calls = 0

    async def page(self, request):
        self.calls += 1
        return SourceSearchPage(results=[])


async def test_private_engine_requires_key_and_validated_query():
    source = Metadata()
    gateway = SearchGateway(Runtime(service_key="x" * 32), source)
    async with TestClient(TestServer(gateway.app)) as client:
        denied = await client.post(
            "/search", json={"platform": "youtube", "query": "test"}
        )
        assert denied.status == 401 and source.calls == 0
        bad = await client.post(
            "/search",
            headers={"X-Service-Key": "x" * 32},
            json={"platform": "spotify", "query": "test"},
        )
        assert bad.status == 400 and source.calls == 0
        accepted = await client.post(
            "/search",
            headers={"X-Service-Key": "x" * 32},
            json={"platform": "youtube", "query": "test"},
        )
        assert accepted.status == 200 and source.calls == 1


@pytest.mark.parametrize(
    "kind", ["redirect", "oversized", "malformed", "busy"]
)
async def test_engine_client_rejects_redirects_large_and_invalid_replies(kind):
    from downloader_contracts.search import SourceSearchRequest

    async def reply(request):
        if kind == "redirect":
            raise web.HTTPFound("http://127.0.0.1/private")
        if kind == "busy":
            return web.Response(status=429)
        if kind == "malformed":
            return web.Response(
                text='{"results":[{"secret":"private-guest-token"}]}'
            )
        return web.Response(body=b"x" * 1_000_001)

    app = web.Application()
    app.router.add_post("/search", reply)
    async with TestServer(app) as server:
        engine = SearchEngineClient(
            Runtime(
                service_key="x" * 32,
                search_engine_url=str(server.make_url("/")),
            )
        )
        with pytest.raises(
            ValueError,
            match="^search_busy$"
            if kind == "busy"
            else "^search_unavailable$",
        ):
            await engine.page(
                SourceSearchRequest(platform="youtube", query="test")
            )
