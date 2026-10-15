"""Shared isolated MySQL fixtures for integration modules."""

import os

import httpx
import pytest_asyncio
from papilio.api.application import create_app

from src.config.providers import infrastructure_providers
from src.config.settings import load_settings


@pytest_asyncio.fixture
async def client(container):
    settings = load_settings()
    assert settings.db is not None
    settings = settings.model_copy(
        update={
            "db": settings.db.model_copy(
                update={"dsn": os.environ["PD_TEST_DATABASE_URL"]}
            )
        }
    )
    app = create_app(
        settings,
        providers=infrastructure_providers(settings),
        middleware=[],
        docs_url=None,
        openapi_url=None,
    )
    key = settings.downloader.service_key.get_secret_value()
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
            headers={"X-Service-Key": key},
        ) as session:
            yield session
