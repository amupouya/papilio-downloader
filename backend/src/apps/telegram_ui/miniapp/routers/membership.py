from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.telegram.audience.memberships.app.interfaces.memberships import (
    ITelegramMemberships,
)
from src.apps.telegram_ui.miniapp.routers.dependencies.session import (
    MiniAppUser,
)
from src.apps.telegram_ui.miniapp.routers.schemas.session import (
    MiniAppMembershipOutput,
    membership_output,
)

router = APIRouter(
    prefix="/telegram/bots/{bot_id:int}/mini-app/membership",
    route_class=DishkaRoute,
)


@router.post(
    "/checks", response_model=APIResponse[MiniAppMembershipOutput, None]
)
async def post_check(
    bot_id: IdType,
    profile: MiniAppUser,
    response: Response,
    memberships: FromDishka[ITelegramMemberships],
) -> APIResponse[MiniAppMembershipOutput, None]:
    """Refresh the user's eligibility after they join the required channels."""
    result = await memberships.check(
        bot_id, profile.telegram_user_id, refresh=True
    )
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[MiniAppMembershipOutput, None].from_data(
        membership_output(result)
    )
