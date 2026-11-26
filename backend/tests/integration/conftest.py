import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from papilio.core.config import CryptoConfig, JWTConfig, get_settings

from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[DownloaderSettings]:
    sample = Path(__file__).resolve().parents[2] / "config.yml.sample"
    monkeypatch.setenv("PAPILIO_CONFIG", str(sample))
    # Papilio's generic overload does not expose the lru_cache methods.
    clear_settings_cache = get_settings.cache_clear  # pyright: ignore[reportFunctionMemberAccess]
    clear_settings_cache()
    try:
        yield get_settings(DownloaderSettings)
    finally:
        clear_settings_cache()


@pytest.fixture
def pg(
    settings: DownloaderSettings, monkeypatch: pytest.MonkeyPatch
) -> DownloaderSettings:
    dsn = os.environ.get("PAPILIO_TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip(
            "Set PAPILIO_TEST_POSTGRES_DSN to a fresh, migrated test database"
        )
    assert settings.db is not None
    monkeypatch.setattr(settings.db, "dsn", dsn)
    settings.crypto = CryptoConfig(
        encryption_key="test-only-papilio-key",
        password_salt="test-only-pepper-not-for-deployment",
    )
    settings.jwt = JWTConfig(
        algorithm="HS256",
        secret_key="test-only-signing-key-not-for-deployment",
        api_secret="test-only-api-secret",
        access_token_expire_minutes=15,
    )
    return settings


@pytest.fixture
def app(pg: DownloaderSettings) -> FastAPI:
    return create_api_app(pg)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client,
    ):
        yield client
