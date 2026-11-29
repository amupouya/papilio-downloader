from asyncio import sleep, timeout
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from os import environ

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangePipeline,
)
from src.bootstrap.events import create_events_app
from src.bootstrap.relay import create_relay_app
from src.settings.config import DownloaderSettings, NatsConfig

from ...conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


async def test_operator_can_browse_preview_and_create_emoji_sets(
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
    pg.nats = NatsConfig(servers=[nats])
    headers = await authorize_admin(app, client, "09120000863", True)
    standard = await client.get(
        "/admin/telegram/emoji/standard", headers=headers
    )
    assert "✅" in standard.json()["data"]["choices"]
    registered = await client.post(
        "/admin/telegram/bots",
        headers=headers,
        json={"token": "123456706:pack-test-token", "owner_telegram_id": 4789},
    )
    assert registered.status_code == 202, registered.text
    bot_id = await complete_registration(app, registered.json()["data"]["id"])
    root = f"/admin/telegram/bots/{bot_id}/emoji/sets"
    changes = f"/admin/telegram/bots/{bot_id}/emoji/changes"
    pipeline = await app.state.dishka_container.get(IEmojiChangePipeline)

    async def outcome(id: int) -> str:
        async with timeout(10):
            while True:
                response = await client.get(f"{changes}/{id}", headers=headers)
                assert response.status_code == 200, response.text
                status = response.json()["data"]["status"]
                if status not in ("queued", "running"):
                    break
                await sleep(0.05)
        return status

    worker = create_events_app(pg, providers=(bot_peer.provider(),))
    relay = create_relay_app(pg)
    async with AsyncExitStack() as stack:
        for kind in ("regular", "custom_emoji"):
            name = f"{kind}_by_bot_123456706"
            created = await client.post(
                root,
                headers=headers,
                data={
                    "name": name,
                    "title": "Test pack",
                    "fallback": "✅",
                    "kind": kind,
                },
                files={
                    "file": (
                        "asset.png",
                        b"\x89PNG\r\n\x1a\nimage",
                        "image/png",
                    )
                },
            )
            assert created.status_code == 202, created.text
            assert created.json()["data"]["name"] == name
            change_id = created.json()["data"]["id"]
            assert created.json()["data"]["status"] == "queued"
            if kind == "regular":
                assert name not in bot_peer.packs
                assert (
                    await client.get(f"{changes}/{change_id}")
                ).status_code == 401
                await worker.start()
                stack.push_async_callback(worker.stop)
                await relay.start()
                stack.push_async_callback(relay.stop)
            assert await outcome(change_id) == "applied"
            assert bot_peer.packs[name] == kind
            listed = await client.get(f"{root}/{name}", headers=headers)
            assert listed.status_code == 200
            assert listed.json()["data"]["kind"] == kind
            (item,) = listed.json()["data"]["items"]
            assert item["emoji"] == "✅" and item["preview_available"]
            assert "private-sticker-file" not in listed.text
            wrong = await client.get(
                f"{root}/{name}/previews/other", headers=headers
            )
            assert wrong.status_code == 404
            preview = await client.get(
                f"{root}/{name}/previews/{item['id']}", headers=headers
            )
            assert preview.status_code == 200, preview.text
            assert preview.headers["content-type"] == "image/png"
            assert preview.content.endswith(b"preview")

            added = await client.post(
                f"{root}/{name}/items",
                headers=headers,
                data={"fallback": "✅"},
                files={
                    "file": (
                        "asset.png",
                        b"\x89PNG\r\n\x1a\nsecond",
                        "image/png",
                    )
                },
            )
            assert added.status_code == 202, added.text
            addition = added.json()["data"]["id"]
            assert await outcome(addition) == "applied"
            assert bot_peer.calls[-1] == (123456706, "addStickerToSet")
            calls = bot_peer.calls.copy()
            assert not await pipeline.apply(addition)
            assert bot_peer.calls == calls

        bot_peer.unavailable.add("addStickerToSet")
        unknown = await client.post(
            f"{root}/{name}/items",
            headers=headers,
            data={"fallback": "✅"},
            files={
                "file": ("asset.png", b"\x89PNG\r\n\x1a\nthird", "image/png")
            },
        )
        assert unknown.status_code == 202, unknown.text
        change_id = unknown.json()["data"]["id"]
        assert await outcome(change_id) == "unconfirmed"
        calls = bot_peer.calls.copy()
        assert not await pipeline.apply(change_id)
        assert bot_peer.calls == calls

    bot_peer.unavailable.add("preview")
    unavailable = await client.get(
        f"{root}/{name}/previews/visible-item", headers=headers
    )
    assert unavailable.status_code == 502
    assert "pack-test-token" not in unavailable.text
