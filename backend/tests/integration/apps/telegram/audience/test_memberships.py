from collections.abc import Awaitable, Callable
from io import BytesIO
from json import loads
from os import environ
from pathlib import Path
from time import time

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from PIL import Image

from scripts.seed.registry import registered_seeds
from scripts.seed.run import run_seeds
from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.dtos.storage import (
    StorageConfigWrite,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangePipeline,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings, NatsConfig
from src.shared.messenger.webhooks import WebhookSecret

from ..conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


@pytest.fixture
async def app(
    pg: DownloaderSettings, bot_peer: BotPeer, tmp_path: Path
) -> FastAPI:
    nats = environ.get("PAPILIO_TEST_NATS_URL")
    if not nats:
        pytest.skip("Requires isolated NATS JetStream")
    pg.nats = NatsConfig(servers=[nats])
    pg.storage.path = str(tmp_path / "files")
    pg.storage.temp_dir = str(tmp_path / "temp")
    assert pg.db is not None
    await run_seeds(pg.db, registered_seeds())
    return create_api_app(pg, providers=(bot_peer.provider(),))


async def test_promotions_use_durable_memberships_and_retain_transitions(
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    bot_number = 123456791
    channel = -1001234567999
    chat = {"id": channel, "type": "channel", "title": "Sponsor"}
    actor = {"id": 671123925, "is_bot": False, "first_name": "Reader"}
    admin = await authorize_admin(app, client, "09120000921", True)
    token = f"{bot_number}:test-promotion-token"
    bot_peer.channels["sponsors"] = channel
    bot_peer.channel_status[(channel, actor["id"])] = "left"

    async def register(credential: str) -> int:
        reply = await client.post(
            "/admin/telegram/bots", headers=admin, json={"token": credential}
        )
        assert reply.status_code == 202, reply.text
        bot_id = await complete_registration(app, reply.json()["data"]["id"])
        return bot_id

    bot_id = await register(token)
    another_bot = await register("123456792:test-promotion-other")
    base = f"/admin/telegram/bots/{bot_id}"
    path = f"{base}/promotions"
    settings = {
        "username": " @Sponsors ",
        "banner_url": "https://example.test/promo.jpg",
    }
    assert (await client.put(path, json=settings)).status_code == 401
    rejected = await client.put(path, json=settings, headers=admin)
    assert rejected.status_code == 409, rejected.text
    bot_peer.channel_status[(channel, bot_number)] = "creator"
    created = await client.put(path, json=settings, headers=admin)
    assert created.status_code == 200, created.text
    item = created.json()["data"]
    assert item["chat_id"] == channel and item["username"] == "sponsors"
    assert item["banner_url"] == settings["banner_url"]
    assert (await client.get(path, headers=admin)).json()["data"] == [item]
    repeated = await client.put(
        path, headers=admin, json={"username": "@sponsors"}
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["data"] == item
    resource = f"{path}/{item['id']}"
    other = f"/admin/telegram/bots/{another_bot}/promotions/{item['id']}"
    assert (await client.get(other, headers=admin)).status_code == 404
    assert (
        await client.patch(resource, headers=admin, json={})
    ).status_code == 400

    subscribed = await client.put(
        f"{base}/webhook/inbox",
        headers=admin,
        json={"base_url": "https://example.test"},
    )
    assert subscribed.status_code == 202, subscribed.text
    change_id = subscribed.json()["data"]["id"]
    pipeline = await app.state.dishka_container.get(IWebhookChangePipeline)
    assert not await pipeline.apply(change_id)
    change_state = await client.get(
        f"{base}/webhook/changes/{change_id}", headers=admin
    )
    assert change_state.json()["data"]["status"] == "applied"
    assert "chat_member" in loads(
        bot_peer.hooks[bot_number]["allowed_updates"]
    )

    inbox = f"/telegram/bots/{bot_id}/updates"
    secret = {"X-Telegram-Bot-Api-Secret-Token": WebhookSecret.derive(token)}

    async def post(data: dict[str, object]) -> None:
        result = await client.post(inbox, headers=secret, json=data)
        assert result.status_code == 204, result.text

    async def message(update_id: int, text: str) -> None:
        await post(
            {
                "update_id": update_id,
                "message": {
                    "message_id": update_id,
                    "date": int(time()),
                    "chat": {"id": actor["id"], "type": "private"},
                    "from": actor,
                    "text": text,
                },
            }
        )

    def change(
        update_id: int, before: str, after: str, at: int
    ) -> dict[str, object]:
        return {
            "update_id": update_id,
            "chat_member": {
                "chat": chat,
                "from": {"id": 999, "is_bot": False, "first_name": "Actor"},
                "date": at,
                "old_chat_member": {"status": before, "user": actor},
                "new_chat_member": {"status": after, "user": actor},
            },
        }

    await message(1, "/start")
    direct_file = "https://example.test/document.pdf"
    await message(2, direct_file)
    assert "عضو کانال‌های زیر شو" in bot_peer.replies[-1][1]
    assert bot_peer.replies[-2][0:2] == ("sendPhoto", settings["banner_url"])
    assert "https://t.me/sponsors" in bot_peer.replies[-1][2]
    checks = bot_peer.membership_reads.count((channel, actor["id"]))
    assert checks == 1

    async with app.state.dishka_container() as scope:
        storage = await scope.get(IStorageConfigService)
        await storage.save(StorageConfigWrite(backend=StorageBackend.LOCAL))
    encoded = BytesIO()
    Image.new("RGB", (48, 28), "navy").save(encoded, format="PNG")
    banner = encoded.getvalue()
    uploaded = await client.post(
        f"{base}/content/images",
        params={"original_name": "banner.png", "mime_type": "image/png"},
        content=banner,
        headers=admin,
    )
    assert uploaded.status_code == 201, uploaded.text
    reference = uploaded.json()["data"]["path"]
    unrelated = await client.put(
        f"/admin/telegram/bots/{another_bot}/promotions",
        headers=admin,
        json={
            "username": "@sponsors",
            "banner_url": reference,
            "active": False,
        },
    )
    assert unrelated.status_code == 400, unrelated.text
    updated = await client.patch(
        resource, headers=admin, json={"banner_url": reference}
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["banner_url"] == reference

    await message(3, direct_file)
    assert bot_peer.photos == [banner]
    assert bot_peer.membership_reads.count((channel, actor["id"])) == checks
    assert "عضو کانال‌های زیر شو" in bot_peer.replies[-1][1]

    event_at = int(time())
    joined = change(4, "left", "member", event_at)
    left = change(6, "member", "left", event_at)
    await post(joined)
    await message(5, direct_file)
    assert "درخواست ثبت شد" in bot_peer.replies[-1][1]
    await post(left)
    await post(joined)
    await post(left)
    await message(7, direct_file)
    assert "عضو کانال‌های زیر شو" in bot_peer.replies[-1][1]
    assert bot_peer.membership_reads.count((channel, actor["id"])) == checks

    memberships = f"{resource}/memberships"
    current = await client.get(f"{memberships}/{actor['id']}", headers=admin)
    assert current.json()["data"]["is_member"] is False
    history = await client.get(
        memberships, headers=admin, params={"telegram_user_id": actor["id"]}
    )
    rows = history.json()["data"]
    assert [(row["update_id"], row["is_member"]) for row in rows] == [
        (6, False),
        (4, True),
    ]
    assert (
        await client.get(f"{other}/memberships", headers=admin)
    ).status_code == 404

    bot_peer.unavailable.add("getChatMember")
    paused = await client.patch(
        resource, headers=admin, json={"active": False, "banner_url": None}
    )
    assert paused.status_code == 200, paused.text
    assert paused.json()["data"]["active"] is False
    assert paused.json()["data"]["banner_url"] is None
    repeated = await client.put(
        path, headers=admin, json={"username": "@sponsors"}
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["data"] == paused.json()["data"]
    await post(change(9, "left", "member", int(time())))
    await message(8, direct_file)
    assert "درخواست ثبت شد" in bot_peer.replies[-1][1]
    assert (await client.delete(resource, headers=admin)).status_code == 405
    retained = await client.get(memberships, headers=admin)
    assert retained.json()["data"] == rows

    profile = await client.get(
        "/admin/bot-users",
        headers=admin,
        params={"telegram_user_id": actor["id"]},
    )
    assert profile.status_code == 200, profile.text
    (owner,) = profile.json()["data"]
    job_path = "/admin/downloader/jobs"
    owner_query = {"profile_id": owner["id"]}
    listing = await client.get(job_path, headers=admin, params=owner_query)
    assert listing.status_code == 200, listing.text
    jobs = listing.json()["data"]
    assert len(jobs) == 2
    for job in jobs:
        cancelled = await client.delete(
            f"{job_path}/{job['id']}/queue", headers=admin, params=owner_query
        )
        assert cancelled.status_code == 204, cancelled.text
