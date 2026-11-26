from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType, KeyType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.buttons.app.interfaces.records import ITelegramButtons
from src.apps.telegram.buttons.domain.dtos.records import TelegramButtonWrite
from src.apps.telegram.buttons.routers.schemas.records import (
    TelegramButtonAppearanceOutput,
    TelegramButtonOutput,
)

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/buttons",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("/{key}", response_model=APIResponse[TelegramButtonOutput, None])
async def get_button(
    bot_id: IdType, key: KeyType, buttons: FromDishka[ITelegramButtons]
) -> APIResponse[TelegramButtonOutput, None]:
    """Read the saved choice for this bot and button."""
    record = await buttons.current(bot_id, key)
    return APIResponse[TelegramButtonOutput, None].from_data(
        TelegramButtonOutput.from_obj(record)
    )


@router.put("/{key}", response_model=APIResponse[TelegramButtonOutput, None])
async def put_button(
    bot_id: IdType,
    key: KeyType,
    data: TelegramButtonWrite,
    buttons: FromDishka[ITelegramButtons],
) -> APIResponse[TelegramButtonOutput, None]:
    """Set the style and icon preferences for a named button."""
    record = await buttons.save(bot_id, key, data)
    return APIResponse[TelegramButtonOutput, None].from_data(
        TelegramButtonOutput.from_obj(record)
    )


@router.get(
    "/{key}/appearance",
    response_model=APIResponse[TelegramButtonAppearanceOutput, None],
)
async def get_appearance(
    bot_id: IdType, key: KeyType, buttons: FromDishka[ITelegramButtons]
) -> APIResponse[TelegramButtonAppearanceOutput, None]:
    """Preview the icon usable by the current bot."""
    result = await buttons.appearance(bot_id, key)
    return APIResponse[TelegramButtonAppearanceOutput, None].from_data(
        TelegramButtonAppearanceOutput.from_obj(result)
    )
