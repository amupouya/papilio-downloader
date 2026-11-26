from asyncio import gather
from datetime import UTC, datetime
from itertools import count

import pytest
from dishka import AsyncContainer
from papilio.errors.exceptions import ConflictException
from papilio.infra.db.transaction import transaction

from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.core.users.stats.app.interfaces.commands import (
    IConfirmedDownloads,
)
from src.apps.core.users.stats.app.interfaces.queries import IUserStats
from src.apps.core.users.stats.domain.dtos.downloads import ConfirmedDownload
from src.apps.core.users.totals.app.interfaces.services import IUserTotals
from src.shared.enums.channels import DownloadChannel

pytestmark = pytest.mark.integration


async def test_confirmations_aggregate_once_by_owner_and_channel(
    user_container: AsyncContainer,
) -> None:
    container = user_container
    async with container() as request:
        start = await request.get(IUserStart)
        owner = await start.register(
            BotUserStart(telegram_user_id=8_000_000_000_002, first_name="A")
        )
        other = await start.register(
            BotUserStart(telegram_user_id=8_000_000_000_003, first_name="B")
        )
        stats = await request.get(IUserStats)
        expected = {
            row.channel: (row.download_count, row.download_bytes)
            for row in await stats.by_channel()
        }

    delivery_ids = count(10_001)
    now = datetime.now(UTC)
    receipt = ConfirmedDownload(
        delivery_id=next(delivery_ids),
        profile_id=owner.id,
        channel=DownloadChannel.INSTAGRAM,
        size_bytes=1_500,
        count=3,
        confirmed_at=now,
    )

    async def record(data: ConfirmedDownload) -> bool:
        async with container() as request:
            command = await request.get(IConfirmedDownloads)
            applied = await command.record(data)
            return applied

    first, replay = await gather(record(receipt), record(receipt))
    assert first != replay
    assert await record(
        ConfirmedDownload(
            delivery_id=next(delivery_ids),
            profile_id=owner.id,
            channel=DownloadChannel.YOUTUBE,
            size_bytes=600,
            confirmed_at=now,
        )
    )
    assert await record(
        ConfirmedDownload(
            delivery_id=next(delivery_ids),
            profile_id=other.id,
            channel=DownloadChannel.INSTAGRAM,
            size_bytes=900,
            confirmed_at=now,
        )
    )
    with pytest.raises(ConflictException):
        await record(receipt.model_copy(update={"profile_id": other.id}))
    with pytest.raises(ConflictException):
        await record(receipt.model_copy(update={"size_bytes": 1_999}))
    with pytest.raises(ConflictException):
        await record(receipt.model_copy(update={"count": 2}))

    for channel, item_count, size in (
        (DownloadChannel.INSTAGRAM, 4, 2_400),
        (DownloadChannel.YOUTUBE, 1, 600),
    ):
        count_before, bytes_before = expected.get(channel, (0, 0))
        expected[channel] = (count_before + item_count, bytes_before + size)

    async with container() as request:
        stats = await request.get(IUserStats)
        totals = await request.get(IUserTotals)
        total = await totals.find_by_profile_id(owner.id)
        assert total is not None
        assert (total.download_count, total.download_bytes) == (4, 2_100)
        other_total = await totals.find_by_profile_id(other.id)
        assert other_total is not None
        assert (
            other_total.download_count,
            other_total.download_bytes,
        ) == (1, 900)
        all_rows = await stats.by_channel()
        own_rows = await stats.by_channel(profile_id=owner.id)
        assert {
            row.channel: (row.download_count, row.download_bytes)
            for row in all_rows
        } == expected
        assert [
            (row.channel, row.download_count, row.download_bytes)
            for row in own_rows
        ] == [
            ("instagram", 3, 1_500),
            ("youtube", 1, 600),
        ]

    aborted = ConfirmedDownload(
        delivery_id=next(delivery_ids),
        profile_id=owner.id,
        channel=DownloadChannel.PH,
        size_bytes=123,
        confirmed_at=now,
    )
    async with container() as request:
        command = await request.get(IConfirmedDownloads)
        with pytest.raises(RuntimeError, match="rollback marker"):
            async with transaction():
                assert await command.record(aborted)
                raise RuntimeError("rollback marker")

    async with container() as request:
        totals = await request.get(IUserTotals)
        total = await totals.find_by_profile_id(owner.id)
        assert total is not None
        assert (total.download_count, total.download_bytes) == (4, 2_100)
        stats = await request.get(IUserStats)
        assert not await stats.by_channel(
            profile_id=owner.id, channel=DownloadChannel.PH
        )
    assert await record(aborted)

    results = await gather(
        *(
            record(
                ConfirmedDownload(
                    delivery_id=next(delivery_ids),
                    profile_id=owner.id,
                    channel=DownloadChannel.PH,
                    size_bytes=100,
                    confirmed_at=now,
                )
            )
            for _ in range(8)
        )
    )
    assert all(results)
    async with container() as request:
        totals = await request.get(IUserTotals)
        total = await totals.find_by_profile_id(owner.id)
        assert total is not None
        assert (total.download_count, total.download_bytes) == (13, 3_023)
        stats = await request.get(IUserStats)
        ph = next(
            row
            for row in await stats.by_channel(profile_id=owner.id)
            if row.channel == "ph"
        )
        assert (ph.download_count, ph.download_bytes) == (9, 923)
