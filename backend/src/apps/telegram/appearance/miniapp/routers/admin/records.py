from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ...app.interfaces.records import (
    IMiniAppAppearanceQuery,
    IMiniAppAppearanceService,
)
from ...domain.dtos.records import MiniAppAppearanceWrite
from ..mappers.records import MiniAppAppearanceMapper
from ..schemas.records import AdminMiniAppAppearanceOutput

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/mini-app/appearance",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[AdminMiniAppAppearanceOutput, None])
async def get_appearance(
    bot_id: IdType,
    bots: FromDishka[ITelegramBots],
    query: FromDishka[IMiniAppAppearanceQuery],
) -> APIResponse[AdminMiniAppAppearanceOutput, None]:
    """Read the bot's current Mini App branding and its logo reference."""
    await bots.get(bot_id)
    record = await query.get(bot_id)
    return APIResponse[AdminMiniAppAppearanceOutput, None].from_data(
        MiniAppAppearanceMapper.admin(record)
    )


@router.put("", response_model=APIResponse[AdminMiniAppAppearanceOutput, None])
async def put_appearance(
    bot_id: IdType,
    data: MiniAppAppearanceWrite,
    appearance: FromDishka[IMiniAppAppearanceService],
) -> APIResponse[AdminMiniAppAppearanceOutput, None]:
    """Replace the bot's Mini App branding."""
    record = await appearance.save(bot_id, data)
    return APIResponse[AdminMiniAppAppearanceOutput, None].from_data(
        MiniAppAppearanceMapper.admin(record)
    )
