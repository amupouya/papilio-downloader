from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationService,
)
from src.apps.telegram.connections.bots.app.services.registrations import (
    BotRegistrations,
)
from src.apps.telegram.connections.bots.domain.dtos.bots import (
    TelegramBotPage,
    TelegramBotWrite,
)
from src.apps.telegram.connections.bots.routers.schemas.accounts import (
    TelegramBotAccountOutput,
)
from src.apps.telegram.connections.bots.routers.schemas.registration import (
    BotRegistrationOutput,
)
from src.shared.http.filters import ListMeta

router = APIRouter(
    prefix="/admin/telegram/bots",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[TelegramBotAccountOutput, ListMeta])
async def get_bots(
    query: Annotated[TelegramBotPage, Query()], bots: FromDishka[ITelegramBots]
) -> APIResponse[TelegramBotAccountOutput, ListMeta]:
    """Show the stored bot inventory and last observed status."""
    page = await bots.list(query)
    return APIResponse[TelegramBotAccountOutput, ListMeta](
        success=True,
        data=TelegramBotAccountOutput.from_objs(page.items),
        meta=ListMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[],
        ),
    )


@router.get(
    "/{id:int}", response_model=APIResponse[TelegramBotAccountOutput, None]
)
async def get_bot(
    id: IdType, bots: FromDishka[ITelegramBots]
) -> APIResponse[TelegramBotAccountOutput, None]:
    """Read the selected bot and its latest status."""
    result = await bots.get(id)
    return APIResponse[TelegramBotAccountOutput, None].from_data(
        TelegramBotAccountOutput.from_obj(result)
    )


@router.post(
    "",
    status_code=202,
    response_model=APIResponse[BotRegistrationOutput, None],
)
async def post_bot(
    data: TelegramBotWrite, command: FromDishka[IBotRegistrationService]
) -> APIResponse[BotRegistrationOutput, None]:
    """Accept a Telegram bot registration for background verification."""
    result = await command.register(data)
    return APIResponse[BotRegistrationOutput, None].from_data(
        BotRegistrationOutput.from_obj(result)
    )


@router.get(
    "/registrations/{id:int}",
    response_model=APIResponse[BotRegistrationOutput, None],
)
async def get_registration(
    id: IdType, registrations: FromDishka[BotRegistrations]
) -> APIResponse[BotRegistrationOutput, None]:
    """Read the observed status of a submitted registration."""
    result = await registrations.get(id)
    return APIResponse[BotRegistrationOutput, None].from_data(
        BotRegistrationOutput.from_obj(result)
    )
