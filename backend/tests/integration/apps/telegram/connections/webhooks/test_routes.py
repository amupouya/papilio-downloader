from asyncio import gather, sleep, timeout
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from json import loads
from os import environ

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangePipeline,
)
from src.bootstrap.events import create_events_app
from src.bootstrap.relay import create_relay_app
from src.settings.config import DownloaderSettings, NatsConfig

from ...conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


async def test_register_observe_and_remove_through_aiogram(
    pg: DownloaderSettings,
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    nats = environ.get("PAPILIO_TEST_NATS_URL")
    if not nats:
        pytest.skip("Requires isolated JetStream")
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
    responses = await gather(
        client.put(path, headers=headers, json=payload),
        client.put(path, headers=headers, json=payload),
    )
    assert sorted(response.status_code for response in responses) == [202, 409]
    result = next(
        response for response in responses if response.status_code == 202
    )
    attempt_id = result.json()["data"]["id"]
    assert result.json()["data"]["status"] == "queued"
    assert not bot_peer.hooks
    assert secret not in result.text
    attempt_path = f"{path}/changes/{attempt_id}"
    assert (await client.get(attempt_path)).status_code == 401
    wrong_bot = await client.get(
        f"/admin/telegram/bots/7/webhook/changes/{attempt_id}", headers=headers
    )
    assert wrong_bot.status_code == 404

    async def outcome(id: int) -> str:
        async with timeout(12):
            while True:
                result = await client.get(
                    f"{path}/changes/{id}", headers=headers
                )
                assert result.status_code == 200, result.text
                assert secret not in result.text
                status = result.json()["data"]["status"]
                if status not in ("queued", "running"):
                    break
                await sleep(0.05)
        return status

    pg.nats = NatsConfig(servers=[nats])
    worker = create_events_app(pg, providers=(bot_peer.provider(),))
    relay = create_relay_app(pg)
    async with AsyncExitStack() as stack:
        await worker.start()
        stack.push_async_callback(worker.stop)
        await relay.start()
        stack.push_async_callback(relay.stop)
        assert await outcome(attempt_id) == "applied"

        applied = bot_peer.hooks[123456703]
        assert applied["url"] == payload["url"]
        assert applied["secret_token"] == secret
        assert applied["drop_pending_updates"] == "false"
        assert loads(applied["allowed_updates"]) == [
            "callback_query",
            "message",
        ]

        current = await client.get(path, headers=headers)
        assert current.json()["data"]["host"] == "bot.example.test"
        assert current.json()["data"]["pending_updates"] == 8
        assert token not in current.text and secret not in current.text
        before = bot_peer.calls.copy()
        pipeline = await app.state.dishka_container.get(IWebhookChangePipeline)
        assert not await pipeline.apply(attempt_id)
        assert bot_peer.calls == before

        bot_peer.unavailable.add("deleteWebhook")
        unknown = await client.delete(path, headers=headers)
        assert unknown.status_code == 202, unknown.text
        assert await outcome(unknown.json()["data"]["id"]) == "unconfirmed"
        current = await client.get(path, headers=headers)
        assert current.json()["data"]["registered"] is True

        bot_peer.unavailable.clear()
        removed = await client.delete(path, headers=headers)
        assert removed.status_code == 202, removed.text
        assert await outcome(removed.json()["data"]["id"]) == "applied"
        status = await client.get(path, headers=headers)
        assert status.json()["data"]["registered"] is False
        assert status.json()["data"]["pending_updates"] == 8
