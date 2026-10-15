"""Reject malformed service keys at real HTTP authentication boundaries."""

import httpx
import pytest
from aiohttp.test_utils import TestClient, TestServer
from dishka import Provider, Scope, make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import Depends, FastAPI
from pydantic import SecretStr

from downloader_bot.config.settings import BotSettings
from downloader_bot.gateway import Gateway
from src.config.security import authenticated
from src.config.settings import Runtime
from src.modules.sources.infra.edge_http import EdgeGateway


@pytest.mark.parametrize("key", [b"wrong", b"\xe9", b"\xff"])
async def test_api_rejects_invalid_keys_with_401(key):
    settings = Runtime(service_key="x" * 32)
    provider = Provider(scope=Scope.APP)
    provider.provide(lambda: settings, provides=Runtime)
    container = make_async_container(provider)
    app = FastAPI()
    setup_dishka(container, app)

    @app.get("/guard", dependencies=[Depends(authenticated)])
    async def guarded():
        return {"ok": True}

    try:
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            valid = await client.get(
                "/guard", headers={b"X-Service-Key": b"x" * 32}
            )
            assert valid.status_code == 200
            rejected = await client.get(
                "/guard", headers={b"X-Service-Key": key}
            )
            assert rejected.status_code == 401
    finally:
        await container.close()


@pytest.mark.parametrize("key", ["wrong", "é", "ÿ"])
async def test_telegram_gateway_rejects_invalid_keys_before_application(key):
    class Recovery:
        calls = 0

        async def recover_once(self):
            self.calls += 1

    recovery = Recovery()
    settings = BotSettings(
        token=SecretStr("test-only"), service_key=SecretStr("x" * 32)
    )
    gateway = Gateway(None, None, settings, None, recovery)
    async with TestClient(TestServer(gateway.app)) as client:
        valid = await client.post(
            "/internal/stars/reconcile",
            headers={"X-Service-Key": "x" * 32},
        )
        assert valid.status == 200 and recovery.calls == 1
        rejected = await client.post(
            "/internal/stars/reconcile", headers={"X-Service-Key": key}
        )
        assert rejected.status == 401 and recovery.calls == 1


@pytest.mark.parametrize("key", ["wrong", "é", "ÿ"])
async def test_source_gateway_rejects_invalid_keys_before_body_parsing(key):
    gateway = EdgeGateway(Runtime(service_key="x" * 32), None, None)
    async with TestClient(TestServer(gateway.app)) as client:
        valid = await client.post(
            "/extract", headers={"X-Engine-Key": "x" * 32}, data="invalid"
        )
        assert valid.status == 400
        rejected = await client.post(
            "/extract", headers={"X-Engine-Key": key}, data="invalid"
        )
        assert rejected.status == 401


@pytest.mark.parametrize("key", [b"\xe9", b"\xff"])
@pytest.mark.parametrize("role", ["telegram", "source"])
async def test_gateway_raw_header_bytes_cannot_trigger_a_500(key, role):
    import asyncio

    config = Runtime(service_key="x" * 32)
    if role == "source":
        app = EdgeGateway(config, None, None).app
        route, header = b"/extract", b"X-Engine-Key"
    else:
        settings = BotSettings(
            token=SecretStr("test-only"), service_key=SecretStr("x" * 32)
        )
        app = Gateway(None, None, settings, None).app
        route, header = b"/internal/stars/reconcile", b"X-Service-Key"
    async with TestServer(app) as server:
        url = server.make_url("/")
        reader, writer = await asyncio.open_connection(url.host, url.port)
        try:
            writer.write(
                b"POST "
                + route
                + b" HTTP/1.1\r\nHost: localhost\r\n"
                + header
                + b": "
                + key
                + b"\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
            )
            await writer.drain()
            async with asyncio.timeout(5):
                status_line = await reader.readline()
            assert status_line.split()[1] == b"401"
        finally:
            writer.close()
            await writer.wait_closed()
