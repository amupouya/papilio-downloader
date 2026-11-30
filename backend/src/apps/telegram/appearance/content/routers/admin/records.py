from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContent,
    ITelegramContentReaderService,
)
from src.apps.telegram.appearance.content.domain.dtos.records import (
    TelegramContentWrite,
)
from src.apps.telegram.appearance.content.routers.schemas.records import (
    TelegramContentOutput,
)

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/content",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[TelegramContentOutput, None])
async def get_content(
    bot_id: IdType,
    content: FromDishka[ITelegramContentReaderService],
) -> APIResponse[TelegramContentOutput, None]:
    """Read the configured bot texts and image links."""
    record = await content.current(bot_id)
    return APIResponse[TelegramContentOutput, None].from_data(
        TelegramContentOutput.from_obj(record)
    )


@router.put("", response_model=APIResponse[TelegramContentOutput, None])
async def put_content(
    bot_id: IdType,
    data: TelegramContentWrite,
    content: FromDishka[ITelegramContent],
) -> APIResponse[TelegramContentOutput, None]:
    """Replace the configured bot texts and image links."""
    record = await content.save(bot_id, data)
    return APIResponse[TelegramContentOutput, None].from_data(
        TelegramContentOutput.from_obj(record)
    )
