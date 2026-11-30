from functools import partial
from typing import Annotated

from aiogram import Dispatcher
from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
)
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType
from pydantic import HttpUrl, ValidationError

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangeService,
)
from src.apps.telegram.connections.webhooks.domain.results.changes import (
    WebhookTarget,
)
from src.apps.telegram.connections.webhooks.routers.schemas.changes import (
    WebhookChangeOutput,
)
from src.apps.telegram_ui.updates.app.interfaces.inbox import ITelegramInbox
from src.apps.telegram_ui.updates.routers.dependencies.payload import (
    read_update_body,
)
from src.apps.telegram_ui.updates.routers.schemas.inbox import ManagedInbox

INBOX_PREFIX = "/telegram/bots"
router = APIRouter(route_class=DishkaRoute)


@router.post(
    f"{INBOX_PREFIX}/{{bot_id:int}}/updates",
    status_code=204,
    response_class=Response,
)
async def post_update(
    bot_id: IdType,
    request: Request,
    inbox: FromDishka[ITelegramInbox],
    secret: Annotated[
        str | None, Header(alias="X-Telegram-Bot-Api-Secret-Token")
    ] = None,
) -> None:
    """Authenticate before reading and dispatching a Telegram update."""
    await inbox.receive(bot_id, secret, partial(read_update_body, request))


@router.put(
    "/admin/telegram/bots/{bot_id:int}/webhook/inbox",
    status_code=202,
    response_model=APIResponse[WebhookChangeOutput, None],
    dependencies=[Depends(require_admin("telegram"))],
)
async def put_inbox(
    bot_id: IdType,
    request: ManagedInbox,
    command: FromDishka[IWebhookChangeService],
    dispatcher: FromDishka[Dispatcher],
) -> APIResponse[WebhookChangeOutput, None]:
    """Accept registration of the managed inbox and its update types."""
    url = f"{str(request.base_url).rstrip('/')}{INBOX_PREFIX}/{bot_id}/updates"
    try:
        callback = HttpUrl(url)
    except ValidationError:
        raise HTTPException(422, "Invalid Telegram inbox address") from None
    target = WebhookTarget(
        str(callback), tuple(dispatcher.resolve_used_update_types())
    )
    result = await command.submit(bot_id, target)
    return APIResponse[WebhookChangeOutput, None].from_data(
        WebhookChangeOutput.from_obj(result)
    )
