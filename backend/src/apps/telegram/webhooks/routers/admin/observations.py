from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.errors.outputs import BaseErrorOut
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.webhooks.app.interfaces.observations import (
    IWebhookObservationQuery,
)
from src.apps.telegram.webhooks.domain.results.observations import (
    WebhookObservationFailure,
)
from src.apps.telegram.webhooks.routers.schemas.observations import (
    TelegramWebhookOutput,
)

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/webhook",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get(
    "",
    response_model=APIResponse[TelegramWebhookOutput, None],
    responses={502: {"model": APIResponse[None, None]}},
)
async def get_webhook(
    bot_id: IdType,
    response: Response,
    webhooks: FromDishka[IWebhookObservationQuery],
) -> APIResponse[TelegramWebhookOutput, None]:
    """Observe the remote webhook and classify provider failures at HTTP."""
    observation = await webhooks.current(bot_id)
    if isinstance(observation, WebhookObservationFailure):
        response.status_code = 502
        message = (
            "Telegram webhook outcome is unconfirmed"
            if observation is WebhookObservationFailure.UNCONFIRMED
            else "Telegram rejected the webhook operation"
        )
        result = APIResponse[TelegramWebhookOutput, None](
            success=False,
            error=BaseErrorOut(
                message=message, message_code=observation.value
            ),
        )
    else:
        result = APIResponse[TelegramWebhookOutput, None].from_data(
            TelegramWebhookOutput.from_obj(observation)
        )
    return result
