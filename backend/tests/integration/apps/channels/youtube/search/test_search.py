from json import dumps

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from dishka import Provider, Scope, provide

from src.apps.channels.youtube.search.app.interfaces.reads import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.app.services.search import (
    YouTubeSearchService,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.enums.failure import SearchFailure
from src.apps.channels.youtube.search.domain.models.pages import SearchPage
from src.apps.channels.youtube.search.infra.http import (
    requests as search_requests,
)
from src.apps.channels.youtube.search.infra.http.client import (
    YouTubeSearchGateway,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL

pytestmark = pytest.mark.integration


def video(video_id: str, title: str, duration: str) -> dict[str, object]:
    return {
        "videoRenderer": {
            "videoId": video_id,
            "title": {"runs": [{"text": title}, {"text": " — test"}]},
            "lengthText": {"simpleText": duration},
            "ownerText": {"runs": [{"text": "Example Channel"}]},
            "thumbnail": {
                "thumbnails": [
                    {"url": "https://i.ytimg.com/low.jpg", "width": 120},
                    {"url": "https://i.ytimg.com/high.jpg", "width": 480},
                ]
            },
        }
    }


def continuation(token: str) -> dict[str, object]:
    return {
        "continuationItemRenderer": {
            "continuationEndpoint": {"continuationCommand": {"token": token}}
        }
    }


@pytest.mark.parametrize("repeat_cursor", [False, True])
async def test_search_and_continuation_through_registered_gateway(
    settings: DownloaderSettings,
    monkeypatch: pytest.MonkeyPatch,
    repeat_cursor: bool,
) -> None:
    calls: list[str] = []

    async def results(request: web.Request) -> web.Response:
        calls.append(request.method)
        assert request.query["search_query"] == "آموزش پایتون + API"
        short = {
            "shortsLockupViewModel": {
                "onTap": {
                    "innertubeCommand": {
                        "reelWatchEndpoint": {"videoId": "short123456"},
                    }
                },
                "overlayMetadata": {"primaryText": {"content": "One Short"}},
                "thumbnailViewModel": {
                    "thumbnailViewModel": {
                        "image": {
                            "sources": [
                                {
                                    "url": "//i.ytimg.com/short.jpg",
                                    "width": 360,
                                }
                            ],
                        }
                    }
                },
            },
        }
        rows = [
            {"channelRenderer": {}},
            video("abcdefghijk", "آموزش", "1:05"),
            {"reelShelfRenderer": {"items": [short]}},
            video("lmnopqrstuv", "Second", "1:02:03"),
        ]
        sections = {
            "contents": [
                {"itemSectionRenderer": {"contents": rows}},
                continuation("next-page-token"),
            ],
        }
        initial = {
            "contents": {
                "twoColumnSearchResultsRenderer": {
                    "primaryContents": {"sectionListRenderer": sections},
                }
            }
        }
        config = {
            "INNERTUBE_CONTEXT": {
                "client": {
                    "clientVersion": "2.20261123.01.00",
                    "visitorData": "visitor-one",
                }
            }
        }
        return web.Response(
            text=(
                f"<script>var ytInitialData = {dumps(initial)};</script>"
                f"<script>ytcfg.set({dumps(config)});</script>"
            ),
            content_type="text/html",
        )

    async def next_results(request: web.Request) -> web.Response:
        calls.append(request.method)
        body = await request.json()
        assert body["continuation"] == "next-page-token"
        assert "query" not in body
        assert body["context"]["client"]["clientVersion"] == "2.20261123.01.00"
        assert body["context"]["client"]["visitorData"] == "visitor-one"
        rows = [video("wxyz1234567", "Next", "0:32")]
        if repeat_cursor:
            rows.append(continuation("next-page-token"))
        return web.json_response(
            {
                "onResponseReceivedCommands": [
                    {
                        "appendContinuationItemsAction": {
                            "continuationItems": rows,
                        }
                    },
                ]
            }
        )

    origin = web.Application()
    origin.router.add_get("/results", results)
    origin.router.add_post("/youtubei/v1/search", next_results)
    async with TestServer(origin) as server, ClientSession() as session:
        base = server.make_url("/")
        port = base.port
        assert port is not None
        transport = PublicHTTPClient(session, PublicURL(frozenset({port})))
        monkeypatch.setattr(search_requests, "_ORIGIN", base)

        class HTTPFixture(Provider):
            @provide(scope=Scope.APP, override=True)
            def client(self) -> PublicHTTPClient:
                return transport

        app = create_api_app(settings, providers=(HTTPFixture(),))
        async with app.router.lifespan_context(app):
            search = await app.state.dishka_container.get(IYouTubeSearch)
            page = await search.search(
                SearchRequest(query="  آموزش پایتون + API  ")
            )
            assert isinstance(page, SearchPage)
            assert [item.video_id for item in page.items] == [
                "abcdefghijk",
                "short123456",
                "lmnopqrstuv",
            ]
            assert page.items[0].title == "آموزش — test"
            assert page.items[0].channel == "Example Channel"
            assert (
                page.items[0].thumbnail_url == "https://i.ytimg.com/high.jpg"
            )
            assert [item.duration_seconds for item in page.items] == [
                65,
                None,
                3723,
            ]
            assert [item.is_short for item in page.items] == [
                False,
                True,
                False,
            ]
            assert page.items[1].title == "One Short"
            assert (
                page.items[1].thumbnail_url == "https://i.ytimg.com/short.jpg"
            )
            assert page.next_cursor is not None
            if repeat_cursor:
                assert await search.next_page(page.next_cursor) is (
                    SearchFailure.REPEATED_CURSOR
                )
            else:
                last = await search.next_page(page.next_cursor)
                assert isinstance(last, SearchPage)
                assert [item.video_id for item in last.items] == [
                    "wxyz1234567"
                ]
                assert last.next_cursor is None
    assert calls == ["GET", "POST"]


@pytest.mark.parametrize(
    ("status", "failure"),
    [(200, SearchFailure.INVALID_RESPONSE), (503, SearchFailure.UNAVAILABLE)],
)
async def test_unusable_response_is_not_an_empty_search(
    monkeypatch: pytest.MonkeyPatch, status: int, failure: SearchFailure
) -> None:
    async def consent(_: web.Request) -> web.Response:
        return web.Response(
            text="<html>Consent required</html>",
            content_type="text/html",
            status=status,
        )

    origin = web.Application()
    origin.router.add_get("/results", consent)
    async with TestServer(origin) as server, ClientSession() as session:
        base = server.make_url("/")
        port = base.port
        assert port is not None
        monkeypatch.setattr(search_requests, "_ORIGIN", base)
        transport = PublicHTTPClient(session, PublicURL(frozenset({port})))
        search = YouTubeSearchService(YouTubeSearchGateway(transport))
        assert await search.search(SearchRequest(query="python")) is failure
