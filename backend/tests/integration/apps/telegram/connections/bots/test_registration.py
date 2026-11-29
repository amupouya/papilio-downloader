from asyncio import sleep, timeout
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from os import environ

import orjson
import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import func, select

from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationCommand,
    IBotRegistrationPipeline,
)
from src.apps.telegram.connections.bots.domain.dtos.records import (
    TelegramBotWrite,
)
from src.apps.telegram.connections.bots.infra.pg.tables import (
    BotRegistrationTable,
)
from src.bootstrap.events import create_events_app
from src.bootstrap.outbox import pending
from src.bootstrap.relay import create_relay_app
from src.settings.config import DownloaderSettings, NatsConfig

from ...conftest import BotPeer

pytestmark = pytest.mark.integration


async def test_registers_via_committed_outbox_and_records_actual_outcomes(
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
    root = "/admin/telegram/bots"
    headers = await authorize_admin(app, client, "09120000864", True)
    malformed = "private-invalid-registration-token"
    invalid = await client.post(
        root, headers=headers, json={"token": malformed}
    )
    assert invalid.status_code == 422
    assert malformed not in invalid.text
    token = "123456707:valid-registration"
    bot_peer.premium[123456707] = True
    accepted = await client.post(
        root, headers=headers, json={"token": token, "owner_telegram_id": 4789}
    )
    assert accepted.status_code == 202, accepted.text
    data = accepted.json()["data"]
    attempt = data["id"]
    assert 10**9 <= attempt < 10**10
    assert data["status"] == "queued"
    assert token not in accepted.text
    assert bot_peer.calls == []

    path = f"{root}/registrations/{attempt}"
    assert (await client.get(path)).status_code == 401
    queued = await client.get(path, headers=headers)
    assert queued.json()["data"] == data

    rejected = await client.post(
        root, headers=headers, json={"token": "123456707:invalid"}
    )
    assert rejected.status_code == 202, rejected.text
    rejected_id = rejected.json()["data"]["id"]
    rejected_path = f"{root}/registrations/{rejected_id}"
    missing = await client.get(f"{root}/registrations/7", headers=headers)
    assert missing.status_code == 404

    database = await app.state.dishka_container.get(DBConnection[PGUnitOfWork])
    async with database.engine.connect() as connection:
        rows = await connection.scalars(
            select(pending.c.payload).where(
                pending.c.queue == "telegram.bots.registration.requested.v1",
            )
        )
        events = [orjson.loads(row)["event"] for row in rows]
    assert {"id": attempt} in events
    assert {"id": rejected_id} in events

    pg.nats = NatsConfig(servers=[nats])
    worker = create_events_app(pg, providers=(bot_peer.provider(),))
    relay = create_relay_app(pg)
    async with AsyncExitStack() as stack:
        await worker.start()
        stack.push_async_callback(worker.stop)
        await relay.start()
        stack.push_async_callback(relay.stop)
        async with timeout(12):
            while True:
                confirmed = (await client.get(path, headers=headers)).json()[
                    "data"
                ]
                failure = (
                    await client.get(rejected_path, headers=headers)
                ).json()["data"]
                if (
                    confirmed["status"] != "queued"
                    and failure["status"] != "queued"
                ):
                    break
                await sleep(0.05)

    assert confirmed["status"] == "confirmed"
    assert confirmed["bot_id"] is not None
    assert confirmed["error_code"] is None
    assert failure["status"] == "failed"
    assert failure["bot_id"] is None
    assert failure["error_code"] == "telegram_bot_rejected"
    bot = await client.get(f"{root}/{confirmed['bot_id']}", headers=headers)
    assert bot.json()["data"]["owner_premium"] is True
    assert bot.json()["data"]["connected"] is True
    assert token not in bot.text
    before = bot_peer.calls.copy()
    pipeline = await app.state.dishka_container.get(IBotRegistrationPipeline)
    await pipeline.verify(attempt)
    await pipeline.verify(rejected_id)
    assert bot_peer.calls == before
    async with database.engine.connect() as connection:
        remaining_credentials = await connection.scalar(
            select(func.count())
            .select_from(BotRegistrationTable)
            .where(
                BotRegistrationTable.__table__.c.id.in_(
                    (attempt, rejected_id)
                ),
                BotRegistrationTable.__table__.c.ciphertext.is_not(None),
            )
        )
    assert remaining_credentials == 0


async def test_registration_and_outbox_follow_the_outer_transaction(
    app: FastAPI, client: AsyncClient, bot_peer: BotPeer
) -> None:
    persisted_ids: list[int] = []

    @transactional
    async def reject_transaction(command: IBotRegistrationCommand) -> None:
        attempt = await command.register(
            TelegramBotWrite.model_validate({"token": "123456708:rolled-back"})
        )
        persisted_ids.append(attempt.id)
        raise InterruptedError("Reject the outer transaction")

    container = app.state.dishka_container
    async with container() as scope:
        command = await scope.get(IBotRegistrationCommand)
        with pytest.raises(InterruptedError):
            await reject_transaction(command)

    (attempt_id,) = persisted_ids
    database = await container.get(DBConnection[PGUnitOfWork])
    async with database.engine.connect() as connection:
        attempt = await connection.scalar(
            select(BotRegistrationTable.__table__.c.id).where(
                BotRegistrationTable.__table__.c.id == attempt_id
            )
        )
        rows = await connection.scalars(
            select(pending.c.payload).where(
                pending.c.queue == "telegram.bots.registration.requested.v1",
            )
        )
        events = [orjson.loads(row)["event"] for row in rows]
    assert attempt is None
    assert not any(event["id"] == attempt_id for event in events)
    assert bot_peer.calls == []
