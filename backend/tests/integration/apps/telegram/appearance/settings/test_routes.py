from collections.abc import Awaitable, Callable
from os import environ

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.core.config import RedisConfig

from scripts.seed.registry import registered_seeds
from scripts.seed.run import run_seeds
from src.apps.telegram.appearance.content.app.interfaces.cache import (
    ITelegramContentCache,
)
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.tg.presentation import Menu
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings

from ...conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


@pytest.fixture
def app(pg: DownloaderSettings, bot_peer: BotPeer) -> FastAPI:
    if redis := environ.get("PAPILIO_TEST_REDIS_URL"):
        pg.redis = RedisConfig(
            url=redis,
            max_connections=4,
            socket_timeout=3,
            socket_connect_timeout=3,
            health_check_interval=0,
        )
    return create_api_app(pg, providers=(bot_peer.provider(),))


async def test_admin_replaces_saved_bot_appearance(
    app: FastAPI,
    client: AsyncClient,
    pg: DownloaderSettings,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    path = "/admin/telegram/bots/1/settings"
    assert (await client.get(path)).status_code == 401
    viewer = await authorize_admin(app, client, "09120000851", False)
    assert (await client.get(path, headers=viewer)).status_code == 403
    headers = await authorize_admin(app, client, "09120000852", True)
    registered = await client.post(
        "/admin/telegram/bots",
        headers=headers,
        json={"token": "123456701:test-token"},
    )
    assert registered.status_code == 202, registered.text
    bot_id = await complete_registration(app, registered.json()["data"]["id"])
    path = f"/admin/telegram/bots/{bot_id}/settings"
    content_path = f"/admin/telegram/bots/{bot_id}/content"
    assert (await client.get(path, headers=headers)).status_code == 404
    assert (await client.get(content_path, headers=headers)).status_code == 404
    assert pg.db is not None
    assert await run_seeds(pg.db, registered_seeds()) == {
        "telegram.welcome": 1
    }
    seeded = await client.get(content_path, headers=headers)
    assert seeded.status_code == 200
    assert "| قابلیت |" in seeded.json()["data"]["texts"]["welcome_markdown"]
    cache = await app.state.dishka_container.get(ITelegramContentCache)
    if pg.redis is not None:
        assert await cache.find(bot_id) is not None

    payload = {
        "name": "Papilio Downloader",
        "description": "Download public media",
        "mini_app_url": "https://mini.example.test/app",
        "delete_after_save": True,
        "ph_delete_after_seconds": 30,
    }
    created = await client.put(path, json=payload, headers=headers)
    assert created.status_code == 200, created.text
    settings = created.json()["data"]
    assert {key: settings[key] for key in payload} == payload

    persisted = await client.get(path, headers=headers)
    assert persisted.json()["data"] == settings
    insecure = {**payload, "mini_app_url": "http://mini.example.test/app"}
    rejected = await client.put(path, json=insecure, headers=headers)
    assert rejected.status_code == 422
    for invalid in (0, 86_401, 1.5, True):
        rejected = await client.put(
            path,
            json={**payload, "ph_delete_after_seconds": invalid},
            headers=headers,
        )
        assert rejected.status_code == 422

    replaced = await client.put(
        path, json={"name": "New name"}, headers=headers
    )
    assert replaced.status_code == 200, replaced.text
    updated = replaced.json()["data"]
    assert updated["name"] == "New name"
    assert updated["id"] == settings["id"]
    assert updated["created_at"] == settings["created_at"]
    assert updated["mini_app_url"] is None
    assert updated["description"] is None
    assert updated["delete_after_save"] is False
    assert updated["ph_delete_after_seconds"] is None

    content = {
        "texts": {"welcome": "**سلام**", "help_markdown": "**راهنما**"},
        "images": {"welcome": "https://assets.example.test/welcome.png"},
    }
    saved = await client.put(content_path, json=content, headers=headers)
    assert saved.status_code == 200
    assert saved.json()["data"] == content
    assert await cache.find(bot_id) is None
    assert await run_seeds(pg.db, registered_seeds()) == {
        "telegram.welcome": 0
    }
    repeated = await client.post(
        "/admin/telegram/bots",
        headers=headers,
        json={"token": "123456701:test-token"},
    )
    assert repeated.status_code == 202
    assert (
        await complete_registration(app, repeated.json()["data"]["id"])
        == bot_id
    )
    assert (await client.get(content_path, headers=headers)).json()[
        "data"
    ] == content
    async with app.state.dishka_container() as scope:
        home = await scope.get(ITelegramHome)
        view = await home.read(bot_id)
    assert "**سلام**" in Menu.text(view)
    assert "<b>راهنما</b>" in Menu.help(view)
    assert (await client.get(path, headers=headers)).json()["data"] == updated
    other = await client.post(
        "/admin/telegram/bots",
        headers=headers,
        json={"token": "123456702:another-token"},
    )
    assert other.status_code == 202
    other_id = await complete_registration(app, other.json()["data"]["id"])
    separate = f"/admin/telegram/bots/{other_id}/content"
    assert (await client.get(separate, headers=headers)).json()[
        "data"
    ] == seeded.json()["data"]
