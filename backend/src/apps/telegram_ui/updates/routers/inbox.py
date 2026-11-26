from typing import Annotated

from aiogram import Dispatcher
from aiogram.enums import UpdateType
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramForbiddenError,
)
from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
)
from papilio.errors.exceptions import NotFoundException
from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import HttpUrl, Secret, UrlConstraints, ValidationError

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhooks,
)
from src.apps.telegram.webhooks.domain.dtos.registration import (
    TelegramWebhookRegistration,
)
from src.apps.telegram_ui.updates.domain.secret import WebhookSecret
from src.apps.telegram_ui.updates.infra.aiogram.updates import TelegramUpdates

INBOX_PREFIX = "/telegram/bots"
router = APIRouter(route_class=DishkaRoute)


class ManagedInbox(BaseDTO):
    base_url: Annotated[HttpUrl, UrlConstraints(allowed_schemes=["https"])]


@router.post(
    f"{INBOX_PREFIX}/{{bot_id:int}}/updates",
    status_code=204,
    response_class=Response,
)
async def post_update(
    bot_id: IdType,
    request: Request,
    bots: FromDishka[ITelegramBots],
    updates: FromDishka[TelegramUpdates],
    secret: Annotated[
        str | None, Header(alias="X-Telegram-Bot-Api-Secret-Token")
    ] = None,
) -> None:
    """Authenticate before reading and dispatching a Telegram update."""
    if secret is None:
        raise HTTPException(403, "Invalid webhook secret")
    try:
        access = await bots.access(bot_id)
    except NotFoundException:
        raise HTTPException(403, "Invalid webhook secret") from None
    if not WebhookSecret.matches(access.token.get_secret_value(), secret):
        raise HTTPException(403, "Invalid webhook secret")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 256 * 1024:
            raise HTTPException(413, "Update exceeds 256 KiB")
        body.extend(chunk)
    try:
        await updates.dispatch(bot_id, access, bytes(body))
    except ValidationError:
        raise HTTPException(422, "Invalid Telegram update") from None
    except TelegramForbiddenError:
        # The recipient blocked the bot or removed it from the chat.
        return
    except (ClientDecodeError, TelegramAPIError):
        raise HTTPException(
            502, "Telegram response could not be confirmed"
        ) from None


@router.put(
    "/admin/telegram/bots/{bot_id:int}/webhook/inbox",
    status_code=204,
    dependencies=[Depends(require_admin("telegram"))],
    response_class=Response,
)
async def put_inbox(
    bot_id: IdType,
    request: ManagedInbox,
    bots: FromDishka[ITelegramBots],
    webhooks: FromDishka[ITelegramWebhooks],
    dispatcher: FromDishka[Dispatcher],
) -> None:
    """Point the selected bot at its managed HTTPS inbox."""
    base_url = request.base_url
    if (
        base_url.query
        or base_url.fragment
        or base_url.username
        or base_url.password
    ):
        raise HTTPException(422, "Provide a plain HTTPS base URL")
    access = await bots.access(bot_id)
    url = f"{str(base_url).rstrip('/')}{INBOX_PREFIX}/{bot_id}/updates"
    try:
        data = TelegramWebhookRegistration(
            url=HttpUrl(url),
            secret_token=Secret(
                WebhookSecret.derive(access.token.get_secret_value())
            ),
            allowed_updates={
                UpdateType(name)
                for name in dispatcher.resolve_used_update_types()
            },
        )
    except ValidationError:
        raise HTTPException(422, "Invalid Telegram inbox address") from None
    await webhooks.register_access(access, data)
