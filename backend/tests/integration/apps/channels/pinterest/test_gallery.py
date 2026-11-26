from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from json import loads

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from anyio import to_thread

from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.gallerydl.worker import extract
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.infra.media.mappers import MediaSourceMapper

pytestmark = pytest.mark.integration


async def test_native_pin_worker_reads_hls_without_previews() -> None:
    async def pin(request: web.Request) -> web.Response:
        assert loads(request.query["data"])["options"]["id"] == "12345"
        return web.json_response(
            {
                "resource_response": {
                    "data": {
                        "id": "12345",
                        "videos": {
                            "video_list": {
                                "V_HLSV4": {
                                    "url": "https://v.pinimg.com/movie.m3u8"
                                }
                            }
                        },
                    }
                }
            }
        )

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
            target = self.urls.parse(url)
            assert target.host == "www.pinterest.com"
            async with self.session.request(
                method, server.make_url(target.raw_path_qs), headers=headers
            ) as response:
                yield response

    site = web.Application()
    site.router.add_get("/resource/PinResource/get/", pin)
    async with TestServer(site) as server, ClientSession() as session:
        result = await to_thread.run_sync(
            extract,
            FixtureHTTP(session, PublicURL()),
            GalleryRequest(
                url="https://www.pinterest.com/pin/12345/",
                category="pinterest",
                subcategories=("pin",),
                hosts=("pinterest.com",),
            ),
        )
    assets = MediaSourceMapper.collection(result, hosts=("pinimg.com",))
    (video,) = assets.items
    assert video.kind is MediaKind.VIDEO
    assert video.manifest is ManifestFormat.HLS
    assert video.url == "https://v.pinimg.com/movie.m3u8"
