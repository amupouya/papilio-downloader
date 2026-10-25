"""Trusted private metadata transport; no source parsing in API processes."""

import asyncio
import secrets

import aiohttp
from aiohttp import web
from pydantic import ValidationError

from downloader_contracts.search import SourceSearchPage, SourceSearchRequest
from src.config.settings import Runtime
from src.modules.sources.infra.search_process import SearchProcess


class SearchGateway:
    def __init__(self, config: Runtime, process: SearchProcess):
        self.config, self.process = config, process
        self.app = web.Application(client_max_size=65536)
        self.app.add_routes(
            [web.post("/search", self.search), web.get("/health", self.health)]
        )

    async def health(self, request):
        return web.json_response(
            {"ready": True, "release": self.config.release}
        )

    async def search(self, request):
        if not secrets.compare_digest(
            request.headers.get("X-Service-Key", "").encode(),
            self.config.service_key.get_secret_value().encode(),
        ):
            raise web.HTTPUnauthorized()
        try:
            query = SourceSearchRequest.model_validate_json(
                await request.read()
            )
        except ValueError:
            raise web.HTTPBadRequest() from None
        try:
            page = await self.process.page(query)
        except ValueError as error:
            return web.json_response(
                {
                    "error": "search_busy"
                    if str(error) == "search_busy"
                    else "search_unavailable"
                },
                status=429 if str(error) == "search_busy" else 503,
            )
        return web.Response(
            text=page.model_dump_json(), content_type="application/json"
        )


class SearchEngineClient:
    def __init__(self, config: Runtime):
        self.config = config

    async def page(self, request: SourceSearchRequest) -> SourceSearchPage:
        if not self.config.search_engine_url:
            raise ValueError("search_disabled")
        try:
            async with aiohttp.ClientSession(
                trust_env=False,
                timeout=aiohttp.ClientTimeout(
                    total=self.config.search_seconds + 2, sock_connect=2
                ),
                headers={
                    "X-Service-Key": self.config.service_key.get_secret_value()
                },
            ) as client:
                async with client.post(
                    self.config.search_engine_url.rstrip("/") + "/search",
                    json=request.model_dump(mode="json"),
                    allow_redirects=False,
                ) as response:
                    if response.status == 429:
                        raise ValueError("search_busy")
                    if response.status != 200:
                        raise ValueError("search_unavailable")
                    # Streaming is necessary to enforce a bound even when the
                    # engine omits Content-Length; chunks are at most 64 KiB.
                    output = bytearray()
                    async for chunk in response.content.iter_chunked(65536):
                        output.extend(chunk)
                        if len(output) > 1_000_000:
                            raise ValueError("search_unavailable")
                    page = SourceSearchPage.model_validate_json(output)
                    return page
        except (aiohttp.ClientError, asyncio.TimeoutError, ValidationError):
            raise ValueError("search_unavailable") from None
