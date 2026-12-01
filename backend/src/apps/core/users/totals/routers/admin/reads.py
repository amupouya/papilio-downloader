"""Permission-checked views of bot users' lifetime usage."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.users.totals.domain.dtos.batch import UserTotalsBatch

from ...app.interfaces.services import IUserTotals
from ..schemas.records import UserTotalOutput

router = APIRouter(
    prefix="/admin/bot-users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("bot-users"))],
)


@router.get("/totals/batch", response_model=APIResponse[UserTotalOutput, None])
async def get_bot_user_totals_batch(
    query: Annotated[UserTotalsBatch, Query()],
    totals: FromDishka[IUserTotals],
) -> APIResponse[UserTotalOutput, None]:
    """Read confirmed download totals for a bounded collection of profiles."""
    rows = await totals.get_by_profile_ids(query)
    return APIResponse[UserTotalOutput, None].from_data(
        UserTotalOutput.from_objs(rows)
    )


@router.get(
    "/{profile_id:int}/totals",
    response_model=APIResponse[UserTotalOutput, None],
)
async def get_bot_user_totals(
    profile_id: IdType,
    totals: FromDishka[IUserTotals],
) -> APIResponse[UserTotalOutput, None]:
    """Read confirmed download totals for one registered profile."""
    total = await totals.get_by_profile_id(profile_id)
    return APIResponse[UserTotalOutput, None].from_data(
        UserTotalOutput.from_obj(total)
    )
