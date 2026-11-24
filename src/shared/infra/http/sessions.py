from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from aiohttp import ClientSession, ClientTimeout, DummyCookieJar

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import (
    PublicConnector,
    PublicResolver,
    PublicURL,
)


@asynccontextmanager
async def public_http_session(
    *, timeout: ClientTimeout, connections: int
) -> AsyncGenerator[PublicHTTPClient]:
    """Own a guarded HTTP pool with an isolated cookie policy."""
    resolver = PublicResolver()
    try:
        async with ClientSession(
            connector=PublicConnector(resolver, limit=connections),
            timeout=timeout,
            cookie_jar=DummyCookieJar(),
            auto_decompress=False,
            headers={"Accept-Encoding": "identity"},
        ) as session:
            yield PublicHTTPClient(session, PublicURL())
    finally:
        await resolver.close()
