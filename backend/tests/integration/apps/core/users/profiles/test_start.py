from asyncio import gather

import pytest
from dishka import AsyncContainer

from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.core.users.profiles.domain.dtos.reads import (
    UserProfileBatch,
    UserProfilePage,
)
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.core.users.profiles.domain.models.db import UserProfileModel
from src.apps.core.users.stats.app.interfaces.reads import IUserStats
from src.apps.core.users.totals.app.interfaces.services import IUserTotals
from src.apps.core.users.totals.domain.dtos.batch import UserTotalsBatch

pytestmark = pytest.mark.integration


async def test_start_preserves_identity_and_initializes_totals(
    user_container: AsyncContainer,
) -> None:
    container = user_container
    telegram_id = 8_000_000_000_001

    async def start(name: str, username: str | None) -> UserProfileModel:
        async with container() as request:
            command = await request.get(IUserStart)
            profile = await command.register(
                BotUserStart(
                    telegram_user_id=telegram_id,
                    first_name=name,
                    username=username,
                )
            )
            return profile

    async with container() as request:
        profiles = await request.get(IUserProfiles)
        assert await profiles.find_by_telegram_id(telegram_id) is None
        starts = await request.get(IUserStart)
        observed = await starts.observe(
            BotUserStart(
                telegram_user_id=telegram_id, first_name="Group member"
            )
        )
        assert observed.last_started_at is None

    first, concurrent = await gather(start("A", "alpha"), start("A", "alpha"))
    assert first.id == concurrent.id == observed.id
    assert first.created_at == concurrent.created_at
    final = await start("B", None)
    assert final.id == first.id
    assert final.created_at == first.created_at
    assert (
        final.last_started_at is not None and first.last_started_at is not None
    )
    assert final.last_started_at >= first.last_started_at
    assert final.first_name == "B"
    assert final.username is None
    async with container() as request:
        profiles = await request.get(IUserProfiles)
        assert await profiles.find_by_telegram_id(telegram_id) == final
        totals = await request.get(IUserTotals)
        total = await totals.find_by_profile_id(final.id)
        assert total is not None
        assert (total.download_count, total.download_bytes) == (0, 0)
        stats = await request.get(IUserStats)
        assert not await stats.by_channel(profile_id=final.id)
        assert await profiles.find_by_id(final.id) == final
        page = await profiles.list(UserProfilePage())
        assert any(profile.id == final.id for profile in page.items)
        ids = [final.id, final.id, 9_000_000_000_001]
        assert list(await profiles.get_by_ids(UserProfileBatch(ids=ids))) == [
            final
        ]
        assert list(
            await totals.get_by_profile_ids(UserTotalsBatch(profile_ids=ids))
        ) == [total]
