from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.bots.domain.dtos.records import (
    TelegramBotPage,
    TelegramBotWrite,
)
from src.apps.telegram.bots.routers.schemas.accounts import (
    TelegramBotAccountOutput,
)

router = APIRouter(
    prefix="/admin/telegram/bots",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get(
    "", response_model=APIResponse[TelegramBotAccountOutput, PagerMeta]
)
async def get_bots(
    query: Annotated[TelegramBotPage, Query()], bots: FromDishka[ITelegramBots]
) -> APIResponse[TelegramBotAccountOutput, PagerMeta]:
    """Show the stored bot inventory and last observed status."""
    page = await bots.list(query)
    return APIResponse[TelegramBotAccountOutput, PagerMeta](
        success=True,
        data=TelegramBotAccountOutput.from_objs(page.items),
        meta=PagerMeta.from_total(
            query.page, query.per_page, page.total_items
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


@router.post("", response_model=APIResponse[TelegramBotAccountOutput, None])
async def post_bot(
    data: TelegramBotWrite, bots: FromDishka[ITelegramBots]
) -> APIResponse[TelegramBotAccountOutput, None]:
    """Verify and save a Telegram bot or replace its credential."""
    result = await bots.register(data)
    return APIResponse[TelegramBotAccountOutput, None].from_data(
        TelegramBotAccountOutput.from_obj(result)
    )
