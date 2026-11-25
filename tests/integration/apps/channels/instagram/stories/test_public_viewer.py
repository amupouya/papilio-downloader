from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from json import dumps, loads

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from yarl import URL

from src.apps.channels.instagram.stories.infra.http.polling import StoryPolling
from src.apps.channels.instagram.stories.infra.http.viewer import (
    InstagramStoryViewer,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("member", [None, "2", "3"])
async def test_public_story_polling_preserves_files_and_exact_selection(
    member: str | None,
) -> None:
    reads = 0
    posted = []

    async def poll(request: web.Request) -> web.Response:
        nonlocal reads
        if request.method == "POST":
            posted.append(await request.text())
            return web.Response(text="ok")
        reads += 1
        if reads == 1:
            return web.Response(text='0{"sid":"sample"}')
        if reads == 2:
            return web.Response(text="40{}")
        assert request.query["sid"] == "sample"
        result = {
            "status": "success",
            "username": "public",
            "serverType": "stories",
            "user": {
                "username": "public",
                "is_private": False,
                "reels": [
                    {
                        "id": "1",
                        "is_video": False,
                        "display_url": "photo-value",
                    },
                    {"id": "2", "is_video": True, "video_url": "video-value"},
                ],
            },
        }
        return web.Response(
            text="42" + dumps(["searchResult", {"data": result}])
        )

    async def guest(_: web.Request) -> web.Response:
        return web.json_response({"token": "public-guest"})

    class LocalHTTP(PublicHTTPClient):
        @asynccontextmanager
        async def request(
            self,
            method: str,
            url: str,
            *,
            headers: Mapping[str, str] | None = None,
            data: bytes | None = None,
        ) -> AsyncGenerator[ClientResponse]:
            target = URL(url)
            assert target.raw_host == "insta-stories-viewer.com"
            async with self.session.request(
                method,
                server.make_url(target.raw_path_qs),
                headers=headers,
                data=data,
            ) as response:
                yield response

    origin = web.Application()
    origin.router.add_get("/connect/", guest)
    origin.router.add_route("*", "/socket.io/", poll)
    async with TestServer(origin) as server, ClientSession() as session:
        viewer = InstagramStoryViewer(
            StoryPolling(LocalHTTP(session, PublicURL()))
        )
        if member == "3":
            with pytest.raises(
                MediaSourceError, match="instagram_story_unavailable"
            ):
                await viewer.read("public", member)
        else:
            group = await viewer.read("public", member)
            assert [item.kind for item in group.items] == (
                [MediaKind.PHOTO, MediaKind.VIDEO]
                if member is None
                else [MediaKind.VIDEO]
            )
            assert group.items[-1].metadata.source_id == "2"
    assert posted[0] == "40" and posted[-1] == "41\x1e1"
    assert loads(posted[1][2:])[1]["username"] == "public"
