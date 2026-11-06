import asyncio
from datetime import datetime, timedelta

import pytest
from papilio.infra.db.uow import MySQLUnitOfWork
from sqlalchemy import select, update

from downloader_contracts.reminders import (
    MembershipResult,
    ReminderPolicy,
    ReminderResult,
)
from src.config.settings import Runtime
from src.modules.engagement.app.commands import EngagementCommands
from src.modules.engagement.domain.models import ReminderDeliveryModel
from src.modules.engagement.infra.tables import ReminderDeliveryTable
from tests.integration.test_native_persistence import (
    container as native_container,
)

container = native_container

pytestmark = pytest.mark.integration


async def call(container, method, *args):
    async with container() as scope:
        return await getattr(await scope.get(EngagementCommands), method)(
            *args
        )


async def enable(container):
    async with container() as scope:
        runtime = await scope.get(Runtime)
        runtime.reminders = ReminderPolicy(
            enabled=True, channel="@amupouya_portal"
        )


async def rows(container):
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        return [
            ReminderDeliveryModel.model_validate(r.model_dump())
            for r in (
                await unit.execute(select(ReminderDeliveryTable))
            ).scalars()
        ]


async def test_batches_are_durable_bounded_and_idempotent(container):
    await enable(container)
    for owner in range(1, 1002):
        await call(container, "register", owner)
    now = datetime(2026, 10, 24, 18)
    counts = await asyncio.gather(
        *(call(container, "plan", now) for _ in range(2))
    )
    assert sum(counts) == 1000
    assert len(await rows(container)) == 1000
    assert await call(container, "plan", now + timedelta(seconds=59)) == 0
    assert await call(container, "plan", now + timedelta(seconds=60)) == 1
    assert await call(container, "plan", now + timedelta(seconds=120)) == 0
    result = await rows(container)
    assert len({r.id for r in result}) == 1001
    assert sum(r.batch == 1 for r in result) == 1000
    assert sum(r.batch == 2 for r in result) == 1


async def test_optout_membership_and_unknown_send_recovery(
    container, monkeypatch
):
    # Keep this membership/recovery scenario separate from Friday's additional
    # support campaign, regardless of the day on which the suite runs.
    now = datetime(2026, 10, 24, 18)
    monkeypatch.setattr(
        "src.modules.engagement.app.commands.utc_now", lambda: now
    )
    await enable(container)
    for owner in (123, 456, 789):
        await call(container, "register", owner)
    await call(container, "preference", 123, False)
    assert not (await call(container, "register", 123)).enabled
    # Plan after the local evening threshold, then move due dates to now.
    due = now.replace(hour=18, minute=0, second=0, microsecond=0)
    await call(container, "plan", due)
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(
                update(ReminderDeliveryTable).values(
                    due_at=now - timedelta(seconds=1),
                    deadline=now + timedelta(hours=1),
                )
            )
    claims = await asyncio.gather(
        call(container, "claim"), call(container, "claim")
    )
    assert all(claims)
    assert len({r.id for r in claims}) == 2
    first, second = claims
    assert not await call(
        container,
        "prepare_send",
        first.id,
        "stale",
        MembershipResult(status="nonmember"),
    )
    assert not await call(
        container,
        "prepare_send",
        first.id,
        first.token,
        MembershipResult(status="member"),
    )
    assert await call(
        container,
        "prepare_send",
        second.id,
        second.token,
        MembershipResult(status="nonmember"),
    )
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(
                update(ReminderDeliveryTable)
                .where(ReminderDeliveryTable.id == second.id)
                .values(lease_until=now - timedelta(seconds=1))
            )
    await call(container, "recover")
    await call(
        container,
        "finish",
        second.id,
        second.token,
        ReminderResult(outcome="sent", receipt=1),
    )
    result = {r.id: r for r in await rows(container)}
    assert result[first.id].status == "skipped"
    assert result[second.id].status == "unknown"
    assert await call(container, "claim") is None
