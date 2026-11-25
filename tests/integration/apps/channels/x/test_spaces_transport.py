from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from yt_dlp.networking import Request

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.infra.ytdlp.transport import ExtractionTransport

pytestmark = pytest.mark.integration


async def test_public_guest_headers_stay_on_spaces_api() -> None:
    seen: list[tuple[str | None, str | None]] = []

    async def record(request: web.Request) -> web.Response:
        seen.append(
            (
                request.headers.get("Authorization"),
                request.headers.get("X-Guest-Token"),
            )
        )
        return web.Response(text="{}")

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
            async with self.session.request(
                method, server.make_url("/probe"), headers=headers, data=data
            ) as response:
                yield response

    app = web.Application()
    app.router.add_route("*", "/probe", record)
    async with TestServer(app) as server, ClientSession() as client:
        for extractor in ("TwitterSpaces", "Twitter"):
            request = ExtractionRequest(
                url="https://x.com/i/spaces/1234567890001",
                extractor=extractor,
                hosts=("x.com", "twimg.com"),
                format="best",
            )
            transport = ExtractionTransport(
                LocalHTTP(client, PublicURL()), request
            )
            for url in (
                "https://api.x.com/1.1/guest/activate.json",
                "https://x.com/i/api/graphql/query/AudioSpaceById",
                "https://video.twimg.com/stream.m3u8",
                "https://x.com/unrelated",
            ):
                reply = await transport._fetch(
                    Request(
                        url,
                        headers={
                            "Authorization": "Bearer sample",
                            "X-Guest-Token": "sample",
                        },
                    ),
                    {},
                )
                reply.close()
    assert seen == [("Bearer sample", "sample")] * 2 + [(None, None)] * 6
