from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Path,
    Response,
    UploadFile,
)
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType, ValueType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangeService,
)
from src.apps.telegram.appearance.emoji.app.interfaces.sets import (
    ITelegramEmoji,
)
from src.apps.telegram.appearance.emoji.app.services.changes import (
    EmojiChanges,
)
from src.apps.telegram.appearance.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiSetCreate,
)
from src.apps.telegram.appearance.emoji.domain.dtos.types import (
    EmojiLabel,
    SetKind,
    SetName,
    SetTitle,
)
from src.apps.telegram.appearance.emoji.domain.models.sets import EmojiPreview
from src.apps.telegram.appearance.emoji.domain.models.standard import (
    StandardEmoji,
)
from src.apps.telegram.appearance.emoji.routers.schemas.changes import (
    EmojiChangeOutput,
)
from src.apps.telegram.appearance.emoji.routers.schemas.sets import (
    EmojiSetOutput,
    StandardEmojiOutput,
)

router = APIRouter(
    prefix="/admin/telegram",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.get(
    "/emoji/standard", response_model=APIResponse[StandardEmojiOutput, None]
)
async def get_standard() -> APIResponse[StandardEmojiOutput, None]:
    """List ordinary Emoji choices available to every bot."""
    return APIResponse[StandardEmojiOutput, None].from_data(
        StandardEmojiOutput(choices=StandardEmoji.choices)
    )


@router.get(
    "/bots/{bot_id:int}/emoji/sets/{name}",
    response_model=APIResponse[EmojiSetOutput, None],
)
async def get_set(
    bot_id: IdType, name: SetName, emoji: FromDishka[ITelegramEmoji]
) -> APIResponse[EmojiSetOutput, None]:
    """Read a regular sticker or custom emoji set by short name."""
    pack = await emoji.get_set(bot_id, name)
    return APIResponse[EmojiSetOutput, None].from_data(
        EmojiSetOutput.from_obj(pack)
    )


@router.get("/bots/{bot_id:int}/emoji/sets/{name}/previews/{item}")
async def get_preview(
    bot_id: IdType,
    name: SetName,
    item: ValueType,
    emoji: FromDishka[ITelegramEmoji],
    motion: bool = False,
) -> Response:
    """Serve a thumbnail or animation belonging to the named set and item."""
    preview = await emoji.preview(bot_id, name, item, motion=motion)
    return emoji_response(preview)


@router.get("/bots/{bot_id:int}/emoji/custom/{emoji_id}/preview")
async def get_custom_preview(
    bot_id: IdType,
    emoji_id: Annotated[str, Path(pattern=r"^[0-9]{1,20}$")],
    emoji: FromDishka[ITelegramEmoji],
) -> Response:
    """Preview an existing custom emoji by its Telegram identity."""
    preview = await emoji.preview_custom(bot_id, emoji_id)
    return emoji_response(preview)


def emoji_response(preview: EmojiPreview) -> Response:
    """Serve scoped Telegram media with a verified file signature."""
    return Response(
        preview.data,
        media_type=preview.media_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


async def read_asset(
    file: UploadFile, fallback: Annotated[EmojiLabel, Form()]
) -> EmojiAsset:
    """Read the bounded static image used by Telegram's sticker methods."""
    if file.content_type not in ("image/png", "image/webp"):
        raise HTTPException(415, "Upload a PNG or WebP image")
    limit = 512 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "Sticker asset exceeds 512 KiB")
    if not data:
        raise HTTPException(422, "Sticker asset is empty")
    filename = (
        "sticker.png" if file.content_type == "image/png" else "sticker.webp"
    )
    return EmojiAsset(data, filename, fallback)


@router.post(
    "/bots/{bot_id:int}/emoji/sets",
    status_code=202,
    response_model=APIResponse[EmojiChangeOutput, None],
)
async def post_set(
    bot_id: IdType,
    asset: Annotated[EmojiAsset, Depends(read_asset)],
    command: FromDishka[IEmojiChangeService],
    name: Annotated[SetName, Form()],
    title: Annotated[SetTitle, Form()],
    kind: Annotated[SetKind, Form()],
) -> APIResponse[EmojiChangeOutput, None]:
    """Accept creation of a new set from one static asset."""
    result = await command.create(
        bot_id, EmojiSetCreate(name, title, kind, asset)
    )
    return APIResponse[EmojiChangeOutput, None].from_data(
        EmojiChangeOutput.from_obj(result)
    )


@router.post(
    "/bots/{bot_id:int}/emoji/sets/{name}/items",
    status_code=202,
    response_model=APIResponse[EmojiChangeOutput, None],
)
async def post_item(
    bot_id: IdType,
    name: SetName,
    asset: Annotated[EmojiAsset, Depends(read_asset)],
    command: FromDishka[IEmojiChangeService],
) -> APIResponse[EmojiChangeOutput, None]:
    """Accept one addition to an existing set."""
    result = await command.add(bot_id, name, asset)
    return APIResponse[EmojiChangeOutput, None].from_data(
        EmojiChangeOutput.from_obj(result)
    )


@router.get(
    "/bots/{bot_id:int}/emoji/changes/{id:int}",
    response_model=APIResponse[EmojiChangeOutput, None],
)
async def get_change(
    bot_id: IdType, id: IdType, changes: FromDishka[EmojiChanges]
) -> APIResponse[EmojiChangeOutput, None]:
    """Read one change under the selected bot."""
    result = await changes.get(bot_id, id)
    return APIResponse[EmojiChangeOutput, None].from_data(
        EmojiChangeOutput.from_obj(result)
    )
