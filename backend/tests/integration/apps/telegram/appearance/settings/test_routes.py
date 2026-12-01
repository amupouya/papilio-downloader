from collections.abc import Awaitable, Callable
from os import environ

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.core.config import RedisConfig
from papilio.infra.db.transaction import transaction

from scripts.seed.registry import registered_seeds
from scripts.seed.run import run_seeds
from src.apps.telegram.appearance.buttons.app.interfaces.cache import (
    ITelegramButtonCache,
)
from src.apps.telegram.appearance.content.app.interfaces.cache import (
    ITelegramContentCache,
)
from src.apps.telegram.appearance.settings.app.interfaces.cache import (
    ITelegramSettingCache,
)
from src.apps.telegram.appearance.settings.app.interfaces.settings import (
    ITelegramSettingRecords,
)
from src.apps.telegram.appearance.settings.domain.models.db import (
    TelegramSettingModel,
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
        "telegram.welcome": 1,
        "telegram.interaction": 1,
        "telegram.presentation": 1,
        "telegram.preferences": 1,
        "telegram.shared_chats": 1,
    }
    seeded = await client.get(content_path, headers=headers)
    assert seeded.status_code == 200
    defaults = seeded.json()["data"]["texts"]
    assert "| منبع |" in defaults["welcome_markdown"]
    assert "| منبع |" in defaults["sources_markdown"]
    assert "| **YouTube** |" in defaults["en_sources_markdown"]
    assert "| Источник |" in defaults["ru_sources_markdown"]
    assert "| 平台 |" in defaults["zh_sources_markdown"]
    assert defaults["help_markdown"]
    assert defaults["search_prompt"]
    assert defaults["status_downloading"].endswith("{position}")
    assert defaults["button_search_pinterest"] == "Pinterest"
    catalogue = await client.get(
        f"/admin/telegram/bots/{bot_id}/buttons", headers=headers
    )
    search = {entry["key"]: entry for entry in catalogue.json()["data"]}[
        "search"
    ]
    assert search["default_style"] == "primary"
    assert search["default_emoji"] == "🔎"
    cache = await app.state.dishka_container.get(ITelegramContentCache)
    profiles = await app.state.dishka_container.get(ITelegramSettingCache)
    button_cache = await app.state.dishka_container.get(ITelegramButtonCache)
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
    if pg.redis is not None:
        cached_setting = await profiles.find(bot_id)
        assert (
            cached_setting is not None
            and cached_setting.name == payload["name"]
        )
        async with app.state.dishka_container() as scope:
            records = await scope.get(ITelegramSettingRecords)
            with pytest.raises(RuntimeError, match="abort the update"):
                async with transaction():
                    await records.save(
                        TelegramSettingModel(
                            bot_id=bot_id, name="Not committed"
                        )
                    )
                    observed = await records.find_current(bot_id)
                    assert (
                        observed is not None
                        and observed.name == "Not committed"
                    )
                    assert await profiles.find(bot_id) == cached_setting
                    raise RuntimeError("abort the update")
        assert await profiles.find(bot_id) == cached_setting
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
    assert await profiles.find(bot_id) is None

    async with app.state.dishka_container() as scope:
        home = await scope.get(ITelegramHome)
        view = await home.read(bot_id)
    assert view.appearance.buttons["search_youtube"].emoji == "▶"
    if pg.redis is not None:
        cached_buttons = await button_cache.find(bot_id)
        assert cached_buttons is not None and not cached_buttons.items
    style = await client.put(
        f"/admin/telegram/bots/{bot_id}/buttons/search_youtube",
        headers=headers,
        json={"style": "success", "emoji": "🎬"},
    )
    assert style.status_code == 200
    assert await button_cache.find(bot_id) is None
    async with app.state.dishka_container() as scope:
        home = await scope.get(ITelegramHome)
        view = await home.read(bot_id)
    assert view.appearance.buttons["search_youtube"].emoji == "🎬"
    if pg.redis is not None:
        cached_buttons = await button_cache.find(bot_id)
        assert cached_buttons is not None
        assert cached_buttons.items[0].key == "search_youtube"

    content = {
        "texts": {
            "welcome": "**سلام**",
            "help_markdown": "**راهنما**",
            "button_download_format_mp3": "صدای {quality}",
        },
        "images": {"welcome": "https://assets.example.test/welcome.png"},
    }
    saved = await client.put(content_path, json=content, headers=headers)
    assert saved.status_code == 200
    effective = saved.json()["data"]
    assert effective["images"] == content["images"]
    assert effective["texts"]["welcome"] == "**سلام**"
    assert "welcome_markdown" not in effective["texts"]
    assert effective["texts"]["help_markdown"] == "**راهنما**"
    assert effective["texts"]["search_prompt"] == defaults["search_prompt"]
    assert effective["texts"]["button_download_format_mp3"] == "صدای {quality}"
    assert await cache.find(bot_id) is None
    assert await run_seeds(pg.db, registered_seeds()) == {
        "telegram.welcome": 0,
        "telegram.interaction": 0,
        "telegram.presentation": 0,
        "telegram.preferences": 0,
        "telegram.shared_chats": 0,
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
    ] == effective
    async with app.state.dishka_container() as scope:
        home = await scope.get(ITelegramHome)
        view = await home.read(bot_id)
        russian = await home.read(bot_id, "ru-RU")
    assert "**سلام**" in Menu.text(view)
    assert "<b>راهنما</b>" in Menu.help(view)
    assert russian.appearance.texts["button_sources"] == "Источники"
    assert "Источники" in (Menu.rich_sources(russian.appearance) or "")
    (settings_button,) = [
        button
        for row in Menu.keys(view).inline_keyboard
        for button in row
        if button.callback_data == "padsp:overview"
    ]
    assert settings_button.style == "success"
    assert (
        russian.appearance.texts["button_add_to_group"] == "Добавить в группу"
    )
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
