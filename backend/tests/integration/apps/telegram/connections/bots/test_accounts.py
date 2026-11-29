from asyncio import Event, create_task, sleep, timeout, wait_for
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from os import environ

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from papilio.security.crypto import decrypt
from sqlalchemy import select, update
from sqlmodel import col
from taskiq.receiver import Receiver

from src.apps.telegram.connections.bots.infra.broker.tasks import observe_bots
from src.apps.telegram.connections.bots.infra.pg.tables import TelegramBotTable
from src.bootstrap.scheduler import create_scheduler
from src.settings.config import DownloaderSettings, NatsConfig

from ...conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


async def test_health_scheduler_updates_premium_and_keeps_bots_separate(
    pg: DownloaderSettings,
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    server = environ.get("PAPILIO_TEST_NATS_URL")
    if not server:
        pytest.skip("Requires isolated JetStream")
    pg.nats = NatsConfig(servers=[server])
    headers = await authorize_admin(app, client, "09120000855", True)
    root = "/admin/telegram/bots"
    token = "123456704:valid-token"
    bot_peer.premium[123456704] = True
    accepted = await client.post(
        root, headers=headers, json={"token": token, "owner_telegram_id": 4789}
    )
    assert accepted.status_code == 202, accepted.text
    bot_id = await complete_registration(app, accepted.json()["data"]["id"])
    detail = await client.get(f"{root}/{bot_id}", headers=headers)
    bot = detail.json()["data"]
    assert bot["owner_premium"] is True and bot["connected"] is True
    assert token not in accepted.text
    assert 10**9 <= bot["id"] < 10**10

    database = await app.state.dishka_container.get(DBConnection[PGUnitOfWork])
    identity = col(TelegramBotTable.id)
    async with database.engine.begin() as connection:
        ciphertext = await connection.scalar(
            select(col(TelegramBotTable.ciphertext)).where(
                identity == bot["id"]
            )
        )
        assert pg.crypto is not None and ciphertext is not None
        assert token not in ciphertext
        assert decrypt(ciphertext, pg.crypto.encryption_key) == token
        await connection.execute(
            update(TelegramBotTable)
            .where(identity == bot["id"])
            .values(checked_at=datetime.now(UTC) - timedelta(minutes=2))
        )

    buttons = f"{root}/{bot['id']}/buttons/download_status"
    choices = {"style": "primary", "emoji": "📥", "custom_emoji_id": "7788"}
    saved = await client.put(buttons, headers=headers, json=choices)
    assert saved.status_code == 200, saved.text
    preview = await client.get(f"{buttons}/appearance", headers=headers)
    assert preview.json()["data"] == {
        "style": "primary",
        "emoji": None,
        "icon_custom_emoji_id": "7788",
    }
    different = await client.post(
        root, headers=headers, json={"token": "123456705:other-token"}
    )
    assert different.status_code == 202, different.text
    other_id = await complete_registration(app, different.json()["data"]["id"])
    absent = await client.get(
        f"{root}/{other_id}/buttons/download_status", headers=headers
    )
    assert absent.status_code == 404

    bot_peer.premium[123456704] = False
    broker, beat = create_scheduler(pg, providers=(bot_peer.provider(),))
    broker.is_worker_process = True
    await broker.startup()
    (source,) = beat.sources
    stop = Event()
    receiver = Receiver(broker, run_startup=False, max_async_tasks=1)
    listener = create_task(receiver.listen(stop))
    try:
        await source.startup()
        try:
            (schedule,) = [
                task
                for task in await source.get_schedules()
                if task.task_name == observe_bots.name
            ]
            await beat.on_ready(source, schedule)
            async with timeout(8):
                while True:
                    current = (
                        await client.get(
                            f"{root}/{bot['id']}", headers=headers
                        )
                    ).json()["data"]
                    if current["owner_premium"] is False:
                        break
                    await sleep(0.05)
        finally:
            await source.shutdown()
    finally:
        stop.set()
        try:
            await wait_for(listener, 10)
        finally:
            await broker.shutdown()

    assert current["connected"] is True
    preview = await client.get(f"{buttons}/appearance", headers=headers)
    assert preview.json()["data"] == {
        "style": "primary",
        "emoji": "📥",
        "icon_custom_emoji_id": None,
    }
