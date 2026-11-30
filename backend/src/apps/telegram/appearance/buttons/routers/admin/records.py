from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtonReaderService,
    ITelegramButtons,
)
from src.apps.telegram.appearance.buttons.domain.dtos.records import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.enums.keys import (
    ButtonCatalog,
    ButtonKey,
)
from src.apps.telegram.appearance.buttons.routers.schemas.records import (
    TelegramButtonAppearanceOutput,
    TelegramButtonOutput,
    TelegramButtonSpecOutput,
)
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContentReaderService,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

router = APIRouter(
    prefix="/admin/telegram/bots/{bot_id:int}/buttons",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get("", response_model=APIResponse[TelegramButtonSpecOutput, None])
async def list_buttons(
    bot_id: IdType,
    bots: FromDishka[ITelegramBots],
    content: FromDishka[ITelegramContentReaderService],
) -> APIResponse[TelegramButtonSpecOutput, None]:
    """Describe the configurable actions and their native defaults."""
    await bots.get(bot_id)
    current = await content.find_current(bot_id)
    defaults = current.buttons if current is not None else {}
    specs = []
    for item in ButtonCatalog.entries:
        preset = defaults.get(item.key)
        specs.append(
            TelegramButtonSpecOutput(
                key=item.key,
                group=item.group,
                default_emoji=(preset.emoji or "") if preset else "",
                default_style=preset.style if preset else None,
            )
        )
    return APIResponse[TelegramButtonSpecOutput, None].from_data(specs)


@router.get("/{key}", response_model=APIResponse[TelegramButtonOutput, None])
async def get_button(
    bot_id: IdType,
    key: ButtonKey,
    buttons: FromDishka[ITelegramButtonReaderService],
) -> APIResponse[TelegramButtonOutput, None]:
    """Read the saved choice for this bot and button."""
    record = await buttons.current(bot_id, key)
    return APIResponse[TelegramButtonOutput, None].from_data(
        TelegramButtonOutput.from_obj(record)
    )


@router.put("/{key}", response_model=APIResponse[TelegramButtonOutput, None])
async def put_button(
    bot_id: IdType,
    key: ButtonKey,
    data: TelegramButtonWrite,
    buttons: FromDishka[ITelegramButtons],
) -> APIResponse[TelegramButtonOutput, None]:
    """Set the style and icon preferences for a named button."""
    record = await buttons.save(bot_id, key, data)
    return APIResponse[TelegramButtonOutput, None].from_data(
        TelegramButtonOutput.from_obj(record)
    )


@router.get(
    "/{key}/appearance",
    response_model=APIResponse[TelegramButtonAppearanceOutput, None],
)
async def get_appearance(
    bot_id: IdType,
    key: ButtonKey,
    buttons: FromDishka[ITelegramButtonReaderService],
) -> APIResponse[TelegramButtonAppearanceOutput, None]:
    """Preview the icon usable by the current bot."""
    result = await buttons.appearance(bot_id, key)
    return APIResponse[TelegramButtonAppearanceOutput, None].from_data(
        TelegramButtonAppearanceOutput.from_obj(result)
    )
