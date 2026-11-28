import json
from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from papilio.core.config import StorageConfig
from yarl import URL

from src.apps.channels.tiktok.videos.infra.http.playback import TikTokPlayback
from src.apps.core.downloader.media.infra.http.transfers import MediaTransfer
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "outcome", ["file", "redirect", "foreign", "wrong_id"]
)
async def test_short_link_borrows_only_its_own_public_playback(
    outcome: str,
    tmp_path: Path,
) -> None:
    video_id = "7667345003827498270"
    post = f"https://www.tiktok.com/@/video/{video_id}"
    cdn = "v16-webapp-prime.tiktok.com"
    content = b"\x00\x00\x00\x18ftypmp42example"
    requests: list[tuple[str | None, str | None]] = []

    class FixtureHTTP(PublicHTTPClient):
        @asynccontextmanager
        async def request(
            self,
            method: str,
            url: str,
            *,
            headers: Mapping[str, str] | None = None,
            data: bytes | None = None,
        ) -> AsyncGenerator[ClientResponse]:
            target = URL(url, encoded=True)
            requests.append((target.host, (headers or {}).get("Cookie")))
            assert target.host in {"vt.tiktok.com", "www.tiktok.com", cdn}
            async with self.session.request(
                method,
                server.make_url(target.raw_path_qs),
                headers=headers,
                data=data,
                allow_redirects=False,
            ) as response:
                yield response

    async def short(_: web.Request) -> web.Response:
        raise web.HTTPFound(post + "?tracking=unused")

    async def page(_: web.Request) -> web.Response:
        item = {
            "id": "1000000000000000000" if outcome == "wrong_id" else video_id,
            "desc": "Test caption",
            "video": {
                "playAddr": (
                    f"https://{'example.org' if outcome == 'foreign' else cdn}"
                    "/original?signature=x%2By"
                ),
                "size": len(content),
            },
            "author": {"uniqueId": "creator"},
            "stats": {"playCount": 0},
        }
        payload = json.dumps(
            {
                "__DEFAULT_SCOPE__": {
                    "webapp.video-detail": {
                        "statusCode": 0,
                        "itemInfo": {"itemStruct": item},
                    },
                },
            }
        )
        response = web.Response(
            content_type="text/html",
            text=(
                '<script type="application/json" '
                f'id="__UNIVERSAL_DATA_FOR_REHYDRATION__">{payload}</script>'
            ),
        )
        response.set_cookie(
            "tt_chain_token", "test-session", domain=".tiktok.com", secure=True
        )
        return response

    async def media(request: web.Request) -> web.Response:
        assert request.headers["Cookie"] == "tt_chain_token=test-session"
        assert request.headers["Origin"] == "https://www.tiktok.com"
        assert request.headers["Referer"] == "https://www.tiktok.com/"
        assert request.raw_path.endswith("signature=x%2By")
        if outcome == "redirect":
            raise web.HTTPFound("https://example.org/other")
        return web.Response(body=content, content_type="video/mp4")

    app = web.Application()
    app.router.add_get("/ZS48Un7Ug/", short)
    app.router.add_get(f"/@/video/{video_id}", page)
    app.router.add_get("/original", media)
    async with TestServer(app) as server, ClientSession() as session:
        http = FixtureHTTP(session, PublicURL())
        playback = TikTokPlayback(http)
        result = await playback.read("https://vt.tiktok.com/ZS48Un7Ug/")
        assert requests == [("vt.tiktok.com", None), ("www.tiktok.com", None)]
        if outcome in {"foreign", "wrong_id"}:
            assert result is None
        else:
            assert result is not None
            (asset,) = result.items
            assert asset.metadata.source_id == video_id
            assert asset.metadata.author_id == "creator"
            assert asset.metadata.views == 0
            assert "test-session" not in repr(asset)
            storage = StorageConfig(
                path=str(tmp_path / "files"),
                temp_dir=str(tmp_path / "temp"),
                max_file_size=1024,
                allowed_extensions=["mp4"],
            )
            transfer = MediaTransfer(http, storage)
            if outcome == "redirect":
                with pytest.raises(MediaSourceError, match="media_http_302"):
                    async with transfer.open(asset):
                        pytest.fail("redirect must not produce a media body")
            else:
                async with transfer.open(asset) as body:
                    assert b"".join(
                        [chunk async for chunk in body.chunks]
                    ) == (content)
            assert requests[-1:] == [(cdn, "tt_chain_token=test-session")]
