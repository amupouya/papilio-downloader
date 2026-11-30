from collections.abc import Awaitable, Callable

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.tg.presentation import Menu

from ...conftest import complete_registration

pytestmark = pytest.mark.integration


async def test_admin_replaces_saved_bot_appearance(
    app: FastAPI,
    client: AsyncClient,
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
    assert (await client.get(separate, headers=headers)).status_code == 404
