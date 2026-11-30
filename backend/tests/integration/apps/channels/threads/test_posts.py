from json import dumps

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

from src.apps.channels.threads.posts.app.services.posts import ThreadsPosts
from src.apps.channels.threads.posts.infra.http.client import (
    ThreadsPostGateway,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


async def test_public_post_selects_only_ordered_attachments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def rendition(name: str, size: int) -> dict[str, object]:
        return {
            "url": f"https://scontent.cdninstagram.com/{name}",
            "width": size,
            "height": size,
        }

    target = {
        "code": "Post_1",
        "media_type": 8,
        "caption": {"text": "Public media"},
        "user": {"username": "author"},
        "carousel_media": [
            {
                "pk": "p1",
                "media_type": 1,
                "image_versions2": {
                    "candidates": [
                        rendition("small.jpg", 480),
                        rendition("original.jpg", 1080),
                    ]
                },
            },
            {
                "pk": "v2",
                "media_type": 2,
                "image_versions2": {
                    "candidates": [rendition("poster.jpg", 700)]
                },
                "video_versions": [
                    rendition("video.mp4", 1080),
                    {
                        "url": "https://cdninstagram.com.example/test.mp4",
                        "width": 4000,
                        "height": 4000,
                    },
                ],
            },
        ],
    }

    async def redirect(request: web.Request) -> web.Response:
        raise web.HTTPFound(f"/@author/post/{request.match_info['code']}")

    async def document(request: web.Request) -> web.Response:
        assert request.headers.get("Cookie") is None
        assert request.headers.get("Authorization") is None
        selected = (
            target
            if request.match_info["code"] != "Private"
            else {
                **target,
                "code": "Private",
                "user": {"text_post_app_is_private": True},
            }
        )
        data = {"posts": [selected, {**target, "code": "Related"}]}
        return web.Response(
            text=(
                '<script data-sjs type="application/json">'
                f"{dumps(data)}</script>"
            )
        )

    app = web.Application()
    app.router.add_get("/t/{code}", redirect)
    app.router.add_get("/@author/post/{code}", document)
    async with TestServer(app) as server, ClientSession() as session:
        origin = server.make_url("/")
        assert origin.port is not None
        monkeypatch.setattr(
            ThreadsPostGateway,
            "origin",
            origin.origin().with_host("localhost"),
        )
        posts = ThreadsPosts(
            ThreadsPostGateway(
                PublicHTTPClient(session, PublicURL(frozenset({origin.port})))
            )
        )
        assets = (await posts.post("Post_1")).items
        assert [item.kind for item in assets] == [
            MediaKind.PHOTO,
            MediaKind.VIDEO,
        ]
        assert [item.url.rsplit("/", 1)[1] for item in assets] == [
            "original.jpg",
            "video.mp4",
        ]
        assert [item.metadata.source_id for item in assets] == ["p1", "v2"]
        assert (
            assets[1].artwork_url
            == "https://scontent.cdninstagram.com/poster.jpg"
        )
        with pytest.raises(MediaSourceError, match="threads_post_unavailable"):
            await posts.post("Missing")
        with pytest.raises(MediaSourceError, match="threads_post_unavailable"):
            await posts.post("Private")
