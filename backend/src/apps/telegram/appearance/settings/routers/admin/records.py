from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettings,
    ITelegramSettingsReaderService,
)
from src.apps.telegram.appearance.settings.domain.dtos.records import (
    TelegramSettingWrite,
)
from src.apps.telegram.appearance.settings.routers.schemas.records import (
    TelegramSettingOutput,
)

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/settings",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[TelegramSettingOutput, None])
async def get_settings(
    bot_id: IdType,
    settings: FromDishka[ITelegramSettingsReaderService],
) -> APIResponse[TelegramSettingOutput, None]:
    """Read the current bot appearance for the administrative panel."""
    record = await settings.current(bot_id)
    return APIResponse[TelegramSettingOutput, None].from_data(
        TelegramSettingOutput.from_obj(record)
    )


@router.put("", response_model=APIResponse[TelegramSettingOutput, None])
async def put_settings(
    bot_id: IdType,
    data: TelegramSettingWrite,
    settings: FromDishka[ITelegramSettings],
) -> APIResponse[TelegramSettingOutput, None]:
    """Replace the bot appearance and return the stored setting."""
    record = await settings.save(bot_id, data)
    return APIResponse[TelegramSettingOutput, None].from_data(
        TelegramSettingOutput.from_obj(record)
    )
