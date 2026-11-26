from collections import OrderedDict
from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from ipaddress import ip_address
from json import loads
from time import monotonic

from aiohttp import (
    ClientError,
    ClientRequest,
    ClientResponse,
    ClientSession,
    ClientTimeout,
)
from aiohttp.connector import Connection
from yarl import URL

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.network import PublicURL, check_public_ip
from src.shared.infra.http.streams import body_chunks

PROXY_PORT_ENV = "PAPILIO_DOWNLOAD_PROXY_PORT"


class PinnedRequest(ClientRequest):
    async def send(self, conn: Connection) -> ClientResponse:
        """Restore the origin after the numeric proxy tunnel is established."""
        if self.server_hostname:
            self.original_url = self.original_url.with_host(
                self.server_hostname
            )
            authority = self.original_url.host_port_subcomponent
            assert authority is not None
            self.headers["Host"] = authority
        result = await super().send(conn)
        return result


class ProxyHTTPClient(PublicHTTPClient):
    _DNS = URL("https://1.1.1.1/dns-query")
    _DNS_TIMEOUT = ClientTimeout(total=6)
    _DNS_MAX_BYTES = 64 * 1024
    _CACHE_SIZE = 128

    def __init__(self, session: ClientSession, port: int) -> None:
        super().__init__(session, PublicURL())
        self.proxy = URL.build(scheme="http", host="127.0.0.1", port=port)
        self.cache: OrderedDict[str, tuple[str, float]] = OrderedDict()

    @asynccontextmanager
    async def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        data: bytes | None = None,
    ) -> AsyncGenerator[ClientResponse]:
        """Send through the operator's local proxy to a verified public IP."""
        target = self.urls.parse(url)
        host = target.raw_host
        assert host is not None
        # Public media and source gateways on this route use TLS CONNECT.
        if target.scheme != "https":
            raise PublicHTTPError(HTTPFailure.INVALID_URL)
        ip = await self.resolve(host)
        check_public_ip(ip)
        safe_headers = {
            key: value
            for key, value in (headers or {}).items()
            if key.lower() not in {"host", "proxy-authorization"}
        }
        try:
            response = await self.session.request(
                method,
                target.with_host(ip),
                server_hostname=host,
                allow_redirects=False,
                proxy=self.proxy,
                headers=safe_headers,
                data=data,
            )
        except (ClientError, TimeoutError):
            raise PublicHTTPError(HTTPFailure.TRANSFER_FAILED) from None
        async with response:
            yield response

    async def resolve(self, host: str) -> str:
        """Resolve and validate a public address before opening a tunnel."""
        try:
            literal = ip_address(host)
        except ValueError:
            literal = None
        if literal is not None:
            check_public_ip(host)
            address = str(literal)
        elif (entry := self.cache.get(host)) and entry[1] > monotonic():
            address = entry[0]
        else:
            address = await self.query_dns(host)
        return address

    async def query_dns(self, host: str) -> str:
        """Query the configured DNS endpoint and cache a verified address."""
        try:
            async with self.session.get(
                self._DNS,
                params={"name": host, "type": "A"},
                headers={"Accept": "application/dns-json"},
                allow_redirects=False,
                proxy=self.proxy,
                timeout=self._DNS_TIMEOUT,
            ) as response:
                if response.status != 200:
                    raise ValueError
                raw = b"".join(
                    [
                        chunk
                        async for chunk in body_chunks(
                            response, max_bytes=self._DNS_MAX_BYTES
                        )
                    ]
                )
            answer = loads(raw)
            if not isinstance(answer, dict) or answer.get("Status") != 0:
                raise ValueError
            addresses = [
                (entry["data"], entry["TTL"])
                for entry in answer.get("Answer", ())
                if entry["type"] == 1
            ]
            if not addresses:
                raise ValueError
            for ip, _ in addresses:
                if ip_address(ip).version != 4:
                    raise ValueError
                check_public_ip(ip)
            address, ttl = addresses[0]
            expires = monotonic() + max(0, min(int(ttl), 60))
        except (ClientError, TimeoutError, TypeError, ValueError, KeyError):
            raise PublicHTTPError(HTTPFailure.TRANSFER_FAILED) from None

        self.cache[host] = (address, expires)
        self.cache.move_to_end(host)
        if len(self.cache) > self._CACHE_SIZE:
            self.cache.popitem(last=False)
        return address
