import asyncio

import pytest
from aiohttp import ClientSession, ClientTimeout

from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.proxy import PinnedRequest, ProxyHTTPClient

pytestmark = pytest.mark.integration


async def test_proxy_tunnels_only_to_a_validated_numeric_destination(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lines: list[bytes] = []

    async def proxy(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            lines.extend((await reader.readuntil(b"\r\n\r\n")).splitlines())
            writer.write(
                b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n"
            )
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    async def resolve(_host: str) -> str:
        return "93.184.216.34"

    async with await asyncio.start_server(proxy, "127.0.0.1", 0) as server:
        _, port = server.sockets[0].getsockname()
        async with ClientSession(
            timeout=ClientTimeout(total=3), request_class=PinnedRequest
        ) as session:
            http = ProxyHTTPClient(session, port)
            with pytest.raises(PublicHTTPError, match="^unsafe_destination$"):
                async with http.open("https://127.0.0.1/"):
                    pytest.fail("must not forward a private destination")
            assert not lines
            monkeypatch.setattr(http, "resolve", resolve)
            with pytest.raises(PublicHTTPError, match="^transfer_failed$"):
                async with http.open("https://www.example.com/media"):
                    pytest.fail("failed proxy must not fall back to direct")
    assert lines[0] == b"CONNECT 93.184.216.34:443 HTTP/1.1"
    assert b"Host: 93.184.216.34" in lines
