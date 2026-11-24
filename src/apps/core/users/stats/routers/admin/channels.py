"""Permission-checked channel statistics across users or for one profile."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles
from src.shared.enums.channels import DownloadChannel

from ...app.interfaces.queries import IUserStats
from ..schemas.channels import ChannelStatsOutput

router = APIRouter(
    prefix="/admin/bot-users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("bot-users"))],
)


@router.get("/stats", response_model=APIResponse[ChannelStatsOutput, None])
async def get_bot_user_stats(
    stats: FromDishka[IUserStats],
    channel: DownloadChannel | None = None,
) -> APIResponse[ChannelStatsOutput, None]:
    """Read confirmed counts and bytes grouped by channel across bot users."""
    rows = await stats.by_channel(channel=channel)
    return APIResponse[ChannelStatsOutput, None].from_data(
        ChannelStatsOutput.from_objs(rows)
    )


@router.get(
    "/{profile_id:int}/stats",
    response_model=APIResponse[ChannelStatsOutput, None],
)
async def get_bot_user_stats_by_profile(
    profile_id: IdType,
    profiles: FromDishka[IUserProfiles],
    stats: FromDishka[IUserStats],
    channel: DownloadChannel | None = None,
) -> APIResponse[ChannelStatsOutput, None]:
    """Read confirmed counts and bytes by channel for a registered profile."""
    await profiles.get_by_id(profile_id)
    rows = await stats.by_channel(profile_id=profile_id, channel=channel)
    return APIResponse[ChannelStatsOutput, None].from_data(
        ChannelStatsOutput.from_objs(rows)
    )
