from importlib import import_module
from pathlib import Path

import pytest
from aiogram import Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.session.base import BaseSession
from httpx import ASGITransport, AsyncClient
from papilio.core.config import HTTPConfig
from papilio.infra.http.connection import HTTPConnection

from src.apps.channels.ph.files.app.interfaces.sources import IFileSource
from src.apps.channels.ph.pages.app.interfaces.extractors import IPageExtractor
from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IYouTubeVideos,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.media.streams.app.interfaces.downloads import (
    IMediaStreams,
)
from src.apps.core.media.streams.app.interfaces.manifests import (
    IManifestTransfer,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_native_settings_and_http_entrypoint_load_without_db_connection(
    settings: DownloaderSettings,
) -> None:
    assert settings.app.modules == [
        "src.apps.core",
        "src.apps.telegram",
        "src.apps.telegram_ui",
        "src.apps.channels",
    ]
    assert settings.db is not None
    app = create_api_app(settings)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client,
    ):
        container = app.state.dishka_container
        assert await container.get(IFileSource)
        assert await container.get(IPageExtractor)
        assert await container.get(IManifestTransfer)
        assert await container.get(IYouTubeVideos)
        assert await container.get(IMediaStreams)
        links = await container.get(ILinkInspectionService)
        assert (
            links.resolve("https://youtu.be/jNQXAC9IVRw").identity
            == "jNQXAC9IVRw"
        )
        assert (await client.get("/openapi.json")).status_code == 404
        assert (await client.get("/docs")).status_code == 404


@pytest.mark.asyncio
async def test_native_outbound_http_pool_lifecycle(
    settings: DownloaderSettings,
) -> None:
    settings.http = HTTPConfig(
        max_connections=4,
        max_keepalive_connections=2,
        keepalive_expiry=10,
        timeout=5,
        connect_timeout=2,
    )
    app = create_api_app(settings)

    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        connection = await container.get(HTTPConnection)
        assert await container.get(HTTPConnection) is connection
        assert connection.client.timeout.connect == 2
        assert not connection.client.follow_redirects
        assert not connection.client.is_closed

    assert connection.client.is_closed


@pytest.mark.asyncio
async def test_discovered_router_and_shared_session_lifecycles(
    settings: DownloaderSettings,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    package = tmp_path / "bootstrap_fixture"
    package.mkdir()
    (package / "__init__.py").touch()
    group = package / "group"
    group.mkdir()
    (group / "__init__.py").touch()
    capability = group / "sample"
    capability.mkdir()
    (capability / "__init__.py").touch()
    domain = capability / "domain"
    domain.mkdir()
    (domain / "__init__.py").touch()
    (capability / "routers.py").write_text(
        """from fastapi import APIRouter

router = APIRouter()

@router.get("/sample")
async def sample():
    return {"owner": "sample"}
"""
    )
    (capability / "tg.py").write_text(
        """from aiogram import Router

events = []

async def startup():
    events.append("startup")

async def shutdown():
    events.append("shutdown")

class TestRouter(Router):
    def __init__(self):
        super().__init__(name="fixture")
        self.startup.register(startup)
        self.shutdown.register(shutdown)
"""
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    settings.app.modules.append("bootstrap_fixture")

    app = create_api_app(settings)
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        dispatcher = await container.get(Dispatcher)
        assert sorted(router.name for router in dispatcher.sub_routers) == [
            "fixture",
            "papilio.downloader",
            "papilio.downloader.shared-chats",
            "papilio.memberships",
            "papilio.telegram.chat-installations",
        ]

        events = import_module("bootstrap_fixture.group.sample.tg").events
        assert events == ["startup"]
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as http:
            response = await http.get("/sample")
            assert response.json() == {"owner": "sample"}
        pool = await container.get(BaseSession)
        assert isinstance(pool, AiohttpSession)
        client = await pool.create_session()
        assert await container.get(BaseSession) is pool
        assert not client.closed

    assert events == ["startup", "shutdown"]
    assert client.closed
