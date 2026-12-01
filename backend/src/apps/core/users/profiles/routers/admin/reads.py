"""Permission-checked bot profile search and lookups."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.users.profiles.domain.dtos.reads import (
    UserProfileBatch,
    UserProfileSearch,
)
from src.shared.http.filters import InputFilter, ListMeta

from ...app.interfaces.reads import IUserProfiles
from ..schemas.outputs import UserProfileOutput

router = APIRouter(
    prefix="/admin/bot-users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("bot-users"))],
)


@router.get("", response_model=APIResponse[UserProfileOutput, ListMeta])
async def get_bot_users(
    query: Annotated[UserProfileSearch, Query()],
    profiles: FromDishka[IUserProfiles],
) -> APIResponse[UserProfileOutput, ListMeta]:
    """Search registered bot users and return their matching page."""
    page = await profiles.search(query)
    return APIResponse[UserProfileOutput, ListMeta](
        success=True,
        data=UserProfileOutput.from_objs(page.items),
        meta=ListMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[
                InputFilter(key="q", title="Search", type="text"),
                InputFilter(
                    key="telegram_user_id",
                    title="Telegram user id",
                    type="number",
                ),
            ],
        ),
    )


@router.get("/batch", response_model=APIResponse[UserProfileOutput, None])
async def get_bot_users_batch(
    query: Annotated[UserProfileBatch, Query()],
    profiles: FromDishka[IUserProfiles],
) -> APIResponse[UserProfileOutput, None]:
    """Read existing bot profiles by a bounded collection of IDs."""
    rows = await profiles.get_by_ids(query)
    return APIResponse[UserProfileOutput, None].from_data(
        UserProfileOutput.from_objs(rows)
    )


@router.get(
    "/{profile_id:int}", response_model=APIResponse[UserProfileOutput, None]
)
async def get_bot_user(
    profile_id: IdType,
    profiles: FromDishka[IUserProfiles],
) -> APIResponse[UserProfileOutput, None]:
    """Read an exact registered bot profile."""
    profile = await profiles.get_by_id(profile_id)
    return APIResponse[UserProfileOutput, None].from_data(
        UserProfileOutput.from_obj(profile)
    )
