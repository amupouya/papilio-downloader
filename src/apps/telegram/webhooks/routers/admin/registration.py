from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhooks,
)
from src.apps.telegram.webhooks.domain.dtos.registration import (
    TelegramWebhookRegistration,
)
from src.apps.telegram.webhooks.routers.schemas.observations import (
    TelegramWebhookOutput,
)

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/webhook",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[TelegramWebhookOutput, None])
async def get_webhook(
    bot_id: IdType,
    webhooks: FromDishka[ITelegramWebhooks],
) -> APIResponse[TelegramWebhookOutput, None]:
    """Observe the current remote webhook and pending updates."""
    result = await webhooks.current(bot_id)
    return APIResponse[TelegramWebhookOutput, None].from_data(
        TelegramWebhookOutput.from_obj(result)
    )


@router.put("", status_code=204, response_class=Response)
async def put_webhook(
    bot_id: IdType,
    data: TelegramWebhookRegistration,
    webhooks: FromDishka[ITelegramWebhooks],
) -> None:
    """Register or replace the configured webhook."""
    await webhooks.register(bot_id, data)


@router.delete("", status_code=204, response_class=Response)
async def delete_webhook(
    bot_id: IdType, webhooks: FromDishka[ITelegramWebhooks]
) -> None:
    """Unregister webhook delivery while preserving pending updates."""
    await webhooks.remove(bot_id)
