from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Response,
    UploadFile,
)
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType, ValueType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.telegram.emoji.app.interfaces.sets import ITelegramEmoji
from src.apps.telegram.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiLabel,
    EmojiSetCreate,
    SetKind,
    SetName,
    SetTitle,
)
from src.apps.telegram.emoji.domain.standard import StandardEmoji
from src.apps.telegram.emoji.routers.schemas.sets import (
    EmojiSetCreatedOutput,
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
) -> Response:
    """Serve only the thumbnail belonging to the named set and item."""
    preview = await emoji.preview(bot_id, name, item)
    return Response(
        preview.data,
        media_type=preview.media_type,
        headers={"X-Content-Type-Options": "nosniff"},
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
    status_code=201,
    response_model=APIResponse[EmojiSetCreatedOutput, None],
)
async def post_set(
    bot_id: IdType,
    asset: Annotated[EmojiAsset, Depends(read_asset)],
    emoji: FromDishka[ITelegramEmoji],
    name: Annotated[SetName, Form()],
    title: Annotated[SetTitle, Form()],
    kind: Annotated[SetKind, Form()],
) -> APIResponse[EmojiSetCreatedOutput, None]:
    """Create a Telegram set with the first static PNG or WebP asset."""
    created = await emoji.create_set(
        bot_id, EmojiSetCreate(name, title, kind, asset)
    )
    return APIResponse[EmojiSetCreatedOutput, None].from_data(
        EmojiSetCreatedOutput(name=created)
    )


@router.post(
    "/bots/{bot_id:int}/emoji/sets/{name}/items",
    status_code=204,
    response_class=Response,
)
async def post_item(
    bot_id: IdType,
    name: SetName,
    asset: Annotated[EmojiAsset, Depends(read_asset)],
    emoji: FromDishka[ITelegramEmoji],
) -> None:
    """Add one static emoji to the selected Telegram set."""
    await emoji.add(bot_id, name, asset)
