from collections.abc import AsyncGenerator

from aiohttp import ClientTimeout
from dishka import Provider, Scope, provide
from papilio.core.config import Settings

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.sessions import public_http_session


class PublicHTTPProvider(Provider):
    def __init__(self, proxy_port: int | None = None) -> None:
        super().__init__()
        self.proxy_port = proxy_port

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
        async with public_http_session(
            timeout=timeout,
            connections=http.max_connections if http else 8,
            proxy_port=self.proxy_port,
        ) as client:
            yield client
