from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.audience.memberships.app.interfaces.history import (
    ITelegramMembershipHistory,
)
from src.apps.telegram.audience.memberships.domain.dtos.events import (
    MembershipHistoryPage,
)
from src.apps.telegram.audience.memberships.routers.schemas.status import (
    MembershipEventOutput,
    MembershipOutput,
)
from src.shared.http.filters import InputFilter, ListMeta

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/promotions/{promotion_id:int}/memberships",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[MembershipEventOutput, ListMeta])
async def list_transitions(
    bot_id: IdType,
    promotion_id: IdType,
    query: Annotated[MembershipHistoryPage, Query()],
    memberships: FromDishka[ITelegramMembershipHistory],
) -> APIResponse[MembershipEventOutput, ListMeta]:
    """List observed joins and leaves, optionally for one Telegram user."""
    page = await memberships.list(bot_id, promotion_id, query)
    return APIResponse[MembershipEventOutput, ListMeta](
        success=True,
        data=MembershipEventOutput.from_objs(page.items),
        meta=ListMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[
                InputFilter(
                    key="telegram_user_id",
                    title="Telegram user id",
                    type="number",
                ),
            ],
        ),
    )


@router.get(
    "/{telegram_user_id:int}",
    response_model=APIResponse[MembershipOutput, None],
)
async def get_status(
    bot_id: IdType,
    promotion_id: IdType,
    telegram_user_id: IdType,
    memberships: FromDishka[ITelegramMembershipHistory],
) -> APIResponse[MembershipOutput, None]:
    """Read a user's latest known membership with its observation time."""
    row = await memberships.get(bot_id, promotion_id, telegram_user_id)
    return APIResponse[MembershipOutput, None].from_data(
        MembershipOutput.from_obj(row)
    )
