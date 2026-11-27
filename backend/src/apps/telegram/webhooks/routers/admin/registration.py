from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.webhooks.app.interfaces.changes import (
    IWebhookChangeCommand,
)
from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhooks,
)
from src.apps.telegram.webhooks.app.services.changes import WebhookChanges
from src.apps.telegram.webhooks.domain.dtos.registration import (
    TelegramWebhookRegistration,
)
from src.apps.telegram.webhooks.domain.results.changes import WebhookTarget
from src.apps.telegram.webhooks.routers.schemas.changes import (
    WebhookChangeOutput,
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


@router.put(
    "", status_code=202, response_model=APIResponse[WebhookChangeOutput, None]
)
async def put_webhook(
    bot_id: IdType,
    data: TelegramWebhookRegistration,
    command: FromDishka[IWebhookChangeCommand],
) -> APIResponse[WebhookChangeOutput, None]:
    """Accept registration or replacement of a custom callback."""
    target = WebhookTarget(
        str(data.url),
        tuple(sorted(update.value for update in data.allowed_updates)),
        data.secret_token,
    )
    result = await command.submit(bot_id, target)
    return APIResponse[WebhookChangeOutput, None].from_data(
        WebhookChangeOutput.from_obj(result)
    )


@router.delete(
    "", status_code=202, response_model=APIResponse[WebhookChangeOutput, None]
)
async def delete_webhook(
    bot_id: IdType, command: FromDishka[IWebhookChangeCommand]
) -> APIResponse[WebhookChangeOutput, None]:
    """Accept removal of the callback while preserving pending updates."""
    result = await command.submit(bot_id, None)
    return APIResponse[WebhookChangeOutput, None].from_data(
        WebhookChangeOutput.from_obj(result)
    )


@router.get(
    "/changes/{id:int}", response_model=APIResponse[WebhookChangeOutput, None]
)
async def get_change(
    bot_id: IdType, id: IdType, changes: FromDishka[WebhookChanges]
) -> APIResponse[WebhookChangeOutput, None]:
    """Read the observed state of one change owned by the selected bot."""
    result = await changes.get(bot_id, id)
    return APIResponse[WebhookChangeOutput, None].from_data(
        WebhookChangeOutput.from_obj(result)
    )
