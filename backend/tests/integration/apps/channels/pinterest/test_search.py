from json import loads

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

from src.apps.channels.pinterest.search.app.services.search import (
    PinterestSearchService,
)
from src.apps.channels.pinterest.search.infra.http import client
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.search import MediaSearchRequest

pytestmark = pytest.mark.integration


async def test_anonymous_search_returns_actionable_images_and_continues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    photo = "https://i.pinimg.com/originals/00/11/22/example.jpg"
    thumbnail = "https://i.pinimg.com/474x/00/11/22/example.jpg"
    unsafe = "https://pinimg.com.example.test/originals/private.jpg"
    pin_id = "e1_" + "x" * 54
    pinned = {
        "id": pin_id,
        "type": "pin",
        "title": " ",
        "grid_title": "An illustrated butterfly",
        "images": {"orig": {"url": photo}, "474x": {"url": thumbnail}},
        "pinner": {"full_name": "Example Pinner"},
    }

    async def search(request: web.Request) -> web.Response:
        assert request.headers.get("X-Pinterest-PWS-Handler") == (
            "www/search/[scope].js"
        )
        assert "Cookie" not in request.headers
        assert "Authorization" not in request.headers
        options = loads(request.query["data"])["options"]
        assert options["query"] == "butterflies"
        if options.get("bookmarks") == ["next-page"]:
            pins = [{"id": "42", "type": "pin", "title": "Shared pin"}]
            bookmark = "-end-"
        else:
            pins = [
                pinned,
                {**pinned, "id": pin_id + "b", "videos": {"video_list": {}}},
                {
                    **pinned,
                    "id": pin_id + "c",
                    "story_pin_data": {
                        "page_count": 2,
                        "static_page_count": 2,
                    },
                },
                {
                    **pinned,
                    "id": pin_id + "d",
                    "images": {"orig": {"url": unsafe}},
                },
                {
                    **pinned,
                    "id": pin_id + "e",
                    "story_pin_data": {
                        "page_count": 1,
                        "static_page_count": 1,
                    },
                },
            ]
            bookmark = "next-page"
        return web.json_response(
            {
                "resource_response": {"data": {"results": pins}},
                "resource": {"options": {"bookmarks": [bookmark]}},
            }
        )

    app = web.Application()
    app.router.add_get("/resource/BaseSearchResource/get/", search)
    async with TestServer(app) as server, ClientSession() as session:
        origin = server.make_url("/")
        assert origin.port is not None
        monkeypatch.setattr(client, "_ORIGIN", origin)
        http = PublicHTTPClient(session, PublicURL(frozenset({origin.port})))
        queries = PinterestSearchService(
            client.PinterestSearchGateway(CatalogueHTTP(http))
        )
        first = await queries.search(MediaSearchRequest(query="butterflies"))
        assert [
            (pin.id, pin.title, pin.url, pin.thumbnail_url, pin.creator)
            for pin in first.items
        ] == [
            (
                pin_id,
                "An illustrated butterfly",
                photo,
                thumbnail,
                "Example Pinner",
            ),
            (
                pin_id + "e",
                "An illustrated butterfly",
                photo,
                thumbnail,
                "Example Pinner",
            ),
        ]
        assert first.next_cursor is not None
        second = await queries.next_page(first.next_cursor)
        assert [pin.url for pin in second.items] == [
            "https://www.pinterest.com/pin/42/"
        ]
        assert second.next_cursor is None
