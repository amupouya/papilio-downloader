from collections.abc import Awaitable, Callable
from json import loads

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from ..conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


async def test_register_observe_and_remove_through_aiogram(
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    assert (
        await client.get("/admin/telegram/bots/1/webhook")
    ).status_code == 401
    headers = await authorize_admin(app, client, "09120000853", True)
    assert (
        await client.get("/admin/telegram/bots/1/webhook", headers=headers)
    ).status_code == 404
    token = "123456703:test-bot-token"
    registered = await client.post(
        "/admin/telegram/bots", headers=headers, json={"token": token}
    )
    assert registered.status_code == 202, registered.text
    bot_id = await complete_registration(app, registered.json()["data"]["id"])
    path = f"/admin/telegram/bots/{bot_id}/webhook"
    initial = await client.get(path, headers=headers)
    assert initial.json()["data"]["registered"] is False
    assert token not in initial.text

    secret = "private-test-webhook-secret"
    payload = {
        "url": "https://bot.example.test/hooks/telegram/updates",
        "secret_token": secret,
        "allowed_updates": ["message", "callback_query", "message"],
    }
    invalid = await client.put(
        path,
        headers=headers,
        json={**payload, "url": "http://bot.example.test"},
    )
    assert invalid.status_code == 422
    assert secret not in invalid.text
    result = await client.put(path, headers=headers, json=payload)
    assert result.status_code == 204, result.text
    applied = bot_peer.hooks[123456703]
    assert applied["url"] == payload["url"]
    assert applied["secret_token"] == secret
    assert applied["drop_pending_updates"] == "false"
    assert loads(applied["allowed_updates"]) == ["callback_query", "message"]

    current = await client.get(path, headers=headers)
    assert current.json()["data"]["host"] == "bot.example.test"
    assert current.json()["data"]["pending_updates"] == 8
    assert token not in current.text and secret not in current.text
    bot_peer.unavailable.add("deleteWebhook")
    unknown = await client.delete(path, headers=headers)
    assert unknown.status_code == 502, unknown.text
    assert (
        unknown.json()["error"]["message_code"]
        == "telegram_webhook_unconfirmed"
    )
    assert token not in unknown.text
    bot_peer.unavailable.clear()
    removed = await client.delete(path, headers=headers)
    assert removed.status_code == 204, removed.text
    status = await client.get(path, headers=headers)
    assert status.json()["data"]["registered"] is False
    assert status.json()["data"]["pending_updates"] == 8
