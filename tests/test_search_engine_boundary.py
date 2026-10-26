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


def test_native_soundcloud_cache_avoids_repeated_public_bootstrap(
    tmp_path, monkeypatch
):
    from yt_dlp import YoutubeDL
    from yt_dlp.extractor.soundcloud import SoundcloudSearchIE

    bootstraps = []

    def public_bootstrap(extractor):
        bootstraps.append(True)
        extractor._CLIENT_ID = "public-test-client-id"
        extractor._store_client_id(extractor._CLIENT_ID)

    monkeypatch.setattr(
        SoundcloudSearchIE, "_update_client_id", public_bootstrap
    )
    with YoutubeDL({"cachedir": str(tmp_path), "quiet": True}) as first:
        SoundcloudSearchIE(first).initialize()
    with YoutubeDL({"cachedir": str(tmp_path), "quiet": True}) as second:
        SoundcloudSearchIE(second).initialize()
    assert bootstraps == [True]


def test_youtube_fast_context_fallback_keeps_native_continuation(monkeypatch):
    from yt_dlp import YoutubeDL
    from yt_dlp.extractor.youtube import YoutubeSearchIE
    from yt_dlp.utils import ExtractorError

    from downloader_contracts.search import SourceSearchRequest
    from src.modules.sources.infra.search_child import youtube

    calls, refreshes = [], []

    def response(self, **kwargs):
        calls.append(dict(kwargs["query"]))
        if len(calls) == 1:
            raise ExtractorError("public context expired")
        return {
            "contents": {
                "twoColumnSearchResultsRenderer": {
                    "primaryContents": {
                        "sectionListRenderer": {"contents": []}
                    }
                }
            }
        }

    def refresh(self, *args):
        refreshes.append(True)
        return self._get_default_ytcfg("web")

    monkeypatch.setattr(YoutubeSearchIE, "_extract_response", response)
    monkeypatch.setattr(YoutubeSearchIE, "_download_ytcfg", refresh)
    with YoutubeDL({"quiet": True, "cachedir": False}) as client:
        page = youtube(
            client,
            SourceSearchRequest(
                platform="youtube",
                query="real phrase",
                continuation={
                    "continuation": {"continuation": "native-next-page"}
                },
            ),
        )
    assert refreshes == [True] and len(calls) == 2
    assert all(call["continuation"] == "native-next-page" for call in calls)
    assert page.results == []


async def test_warm_child_reuses_imports_and_restarts_after_timeout(
    monkeypatch,
):
    import asyncio
    import sys

    from downloader_contracts.search import SourceSearchRequest
    from src.modules.sources.infra.search_process import SearchProcess

    spawn = asyncio.create_subprocess_exec
    children = []
    script = """import json,sys,time
print('{"ready":true}',flush=True)
for line in sys.stdin:
 q=json.loads(line)
 if q['query']=='hang':time.sleep(30)
 print('{"results":[]}',flush=True)
"""

    async def child(*args, **kwargs):
        process = await spawn(sys.executable, "-u", "-c", script, **kwargs)
        children.append(process)
        return process

    monkeypatch.setattr(asyncio, "create_subprocess_exec", child)
    engine = SearchProcess(Runtime(search_seconds=5, service_key="x" * 32))
    request = SourceSearchRequest(platform="soundcloud", query="real phrase")
    try:
        await engine.warm()
        await engine.page(request)
        await engine.page(request)
        assert len(children) == 1
        engine.seconds = 0.05
        with pytest.raises(ValueError, match="^search_unavailable$"):
            await engine.page(request.model_copy(update={"query": "hang"}))
        assert children[0].returncode is not None
        engine.seconds = 2
        await engine.page(request)
        assert len(children) == 2
        engine.used = 127
        await engine.page(request)
        assert engine.process is None
        await engine.page(request)
        assert len(children) == 3
    finally:
        await engine.close()
    assert all(process.returncode is not None for process in children)


async def test_warm_child_cancellation_releases_slot_without_stale_reply(
    monkeypatch,
):
    import asyncio
    import sys

    from downloader_contracts.search import SourceSearchRequest
    from src.modules.sources.infra.search_process import SearchProcess

    spawn = asyncio.create_subprocess_exec
    script = """import sys,time
print('{"ready":true}',flush=True)
for line in sys.stdin:time.sleep(30)
"""

    async def child(*args, **kwargs):
        return await spawn(sys.executable, "-u", "-c", script, **kwargs)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", child)
    engine = SearchProcess(Runtime(search_seconds=5, service_key="x" * 32))
    await engine.warm()
    child_process = engine.process
    task = asyncio.create_task(
        engine.page(SourceSearchRequest(platform="soundcloud", query="hang"))
    )
    await asyncio.sleep(0.02)
    with pytest.raises(ValueError, match="^search_busy$"):
        await engine.page(
            SourceSearchRequest(platform="youtube", query="other")
        )
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert child_process.returncode is not None
    assert engine.process is None and not engine.capacity.locked()
