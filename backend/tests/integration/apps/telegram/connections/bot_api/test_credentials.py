from asyncio import to_thread
from collections.abc import Awaitable, Callable
from os import environ
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.core.config import RedisConfig
from papilio.infra.redis.client import RedisClient, resolve
from typer.testing import CliRunner

from src.apps.telegram.connections.bot_api.app.interfaces.credentials import (
    IBotAPISettingsRecords,
)
from src.apps.telegram.connections.bot_api.cli import server
from src.apps.telegram.connections.bot_api.infra.redis.repositories import (
    credentials,
)
from src.bootstrap.cli import app as operator_cli
from src.settings.config import DownloaderSettings

pytestmark = pytest.mark.integration


@pytest.fixture
def pg(pg: DownloaderSettings) -> DownloaderSettings:
    if url := environ.get("PAPILIO_TEST_REDIS_URL"):
        pg.redis = RedisConfig(
            url=url,
            max_connections=4,
            socket_timeout=1,
            socket_connect_timeout=1,
            health_check_interval=0,
        )
    return pg


async def test_credentials_are_saved_cached_and_read_by_the_launcher(
    app: FastAPI,
    client: AsyncClient,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = "/admin/telegram/bot-api"
    assert (await client.get(path)).status_code == 401
    reader = await authorize_admin(app, client, "09120000942", False)
    assert (await client.get(path, headers=reader)).status_code == 403
    operator = await authorize_admin(app, client, "09120000943", True)
    assert (await client.get(path, headers=operator)).json()["data"] == {
        "api_id": None
    }
    invalid_hash = "rejected-secret-value"
    rejected = await client.put(
        path,
        headers=operator,
        json={"api_id": 42, "api_hash": invalid_hash},
    )
    assert rejected.status_code == 422
    assert invalid_hash not in rejected.text
    redis = await app.state.dishka_container.get(RedisClient | None)
    key = credentials.BotAPISettingsCache.key
    for api_id, marker in ((42, "a"), (43, "b")):
        api_hash = marker * 32
        saved = await client.put(
            path,
            headers=operator,
            json={"api_id": api_id, "api_hash": api_hash},
        )
        assert saved.status_code == 200, saved.text
        assert saved.json()["data"] == {"api_id": api_id}
        if redis is not None:
            assert await resolve(redis.client.get(key)) is None
        current = await client.get(path, headers=operator)
        assert current.json()["data"] == {"api_id": api_id}
        if redis is not None:
            assert await resolve(redis.client.get(key)) == str(api_id)
            assert await resolve(redis.client.ttl(key)) > 0

    async with app.state.dishka_container() as scope:
        records = await scope.get(IBotAPISettingsRecords)
        record = await records.current()
        assert record is not None
        assert record.encrypted_hash != "b" * 32

    def launch(
        binary: str, args: tuple[str, ...], env: dict[str, str]
    ) -> None:
        assert binary == "telegram-bot-api"
        assert "--local" in args
        assert "--http-ip-address=127.0.0.1" in args
        assert "--http-port=8089" in args
        assert env["TELEGRAM_API_ID"] == "43"
        assert env["TELEGRAM_API_HASH"] == "b" * 32
        assert all("b" * 32 not in argument for argument in args)

    monkeypatch.setattr(server, "execvpe", launch)
    result = await to_thread(
        CliRunner().invoke,
        operator_cli,
        [
            "telegram",
            "run-bot-api",
            "--port",
            "8089",
            "--data-dir",
            str(tmp_path / "telegram"),
        ],
    )
    assert result.exit_code == 0, result.exception
    assert "b" * 32 not in result.output
