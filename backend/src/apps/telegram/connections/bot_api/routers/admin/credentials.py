from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.connections.bot_api.app.interfaces.credentials import (
    IBotAPISettings,
    IBotAPISettingsReaderService,
)
from src.apps.telegram.connections.bot_api.domain.dtos.credentials import (
    BotAPIWrite,
)
from src.apps.telegram.connections.bot_api.routers.schemas.credentials import (
    BotAPISettingsOutput,
)

router = APIRouter(
    prefix="/admin/telegram/bot-api",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[BotAPISettingsOutput, None])
async def get_credentials(
    settings: FromDishka[IBotAPISettingsReaderService],
) -> APIResponse[BotAPISettingsOutput, None]:
    """Read the installation's configured API ID, if available."""
    api_id = await settings.api_id()
    return APIResponse[BotAPISettingsOutput, None].from_data(
        BotAPISettingsOutput(api_id=api_id)
    )


@router.put("", response_model=APIResponse[BotAPISettingsOutput, None])
async def put_credentials(
    data: BotAPIWrite,
    settings: FromDishka[IBotAPISettings],
) -> APIResponse[BotAPISettingsOutput, None]:
    """Replace the shared Bot API credentials and return the saved ID."""
    api_id = await settings.save(data)
    return APIResponse[BotAPISettingsOutput, None].from_data(
        BotAPISettingsOutput(api_id=api_id)
    )
