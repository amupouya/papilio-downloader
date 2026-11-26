from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack, asynccontextmanager
from os import environ

from aiohttp import (
    ClientRequest,
    ClientSession,
    ClientTimeout,
    DummyCookieJar,
    TCPConnector,
)

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import (
    PublicConnector,
    PublicResolver,
    PublicURL,
)
from src.shared.infra.http.proxy import (
    PROXY_PORT_ENV,
    PinnedRequest,
    ProxyHTTPClient,
)


@asynccontextmanager
async def public_http_session(
    *, timeout: ClientTimeout, connections: int, proxy_port: int | None = None
) -> AsyncGenerator[PublicHTTPClient]:
    """Own a guarded HTTP pool with an isolated cookie policy."""
    async with AsyncExitStack() as resources:
        if proxy_port is None:
            resolver = PublicResolver()
            resources.push_async_callback(resolver.close)
            connector = PublicConnector(resolver, limit=connections)
            request_class = ClientRequest
        else:
            connector = TCPConnector(limit=connections)
            request_class = PinnedRequest
        async with ClientSession(
            connector=connector,
            request_class=request_class,
            timeout=timeout,
            cookie_jar=DummyCookieJar(),
            auto_decompress=False,
            headers={"Accept-Encoding": "identity"},
        ) as session:
            yield (
                PublicHTTPClient(session, PublicURL())
                if proxy_port is None
                else ProxyHTTPClient(session, proxy_port)
            )


def worker_proxy_port() -> int | None:
    """Read only the proxy port explicitly passed to the native worker."""
    value = environ.get(PROXY_PORT_ENV)
    return int(value) if value is not None else None
