from collections.abc import AsyncGenerator

from aiohttp import ClientSession, ClientTimeout, DummyCookieJar
from dishka import Provider, Scope, provide
from papilio.core.config import Settings

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import (
    PublicConnector,
    PublicResolver,
    PublicURL,
)


class PublicHTTPProvider(Provider):
    @provide(scope=Scope.APP)
    async def public_http(
        self, settings: Settings
    ) -> AsyncGenerator[PublicHTTPClient]:
        """Own the shared pool for public HTTP requests."""
        http = settings.http
        timeout = ClientTimeout(
            total=300,
            connect=http.connect_timeout if http else 10,
            sock_read=http.timeout if http else 30,
        )
        resolver = PublicResolver()
        try:
            connector = PublicConnector(
                resolver, limit=http.max_connections if http else 8
            )
            async with ClientSession(
                connector=connector,
                timeout=timeout,
                cookie_jar=DummyCookieJar(),
                auto_decompress=False,
                headers={"Accept-Encoding": "identity"},
            ) as session:
                yield PublicHTTPClient(session, PublicURL())
        finally:
            await resolver.close()
