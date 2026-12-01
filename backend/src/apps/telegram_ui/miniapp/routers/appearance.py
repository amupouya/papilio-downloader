from collections.abc import AsyncIterator
from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka, inject
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from papilio.api.responses.envelope import APIResponse
from papilio.errors.exceptions import NotFoundException
from papilio.types.aliases import IdType

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.core.storage.files.domain.models.downloads import FileDownload
from src.apps.telegram.appearance.content.app.interfaces.images import (
    ITelegramImages,
)
from src.apps.telegram.appearance.miniapp.app.interfaces.appearance import (
    IMiniAppAppearanceReaderService,
)

from .dependencies.session import require_mini_app_user
from .schemas.appearance import MiniAppAppearanceOutput

router = APIRouter(
    prefix="/telegram/bots/{bot_id:int}/mini-app/appearance",
    route_class=DishkaRoute,
    dependencies=[Depends(require_mini_app_user)],
)


@inject
async def open_logo(
    bot_id: IdType,
    query: FromDishka[IMiniAppAppearanceReaderService],
    images: FromDishka[ITelegramImages],
    downloads: FromDishka[IFileDownload],
) -> AsyncIterator[FileDownload]:
    """Open only the configured logo for the authenticated bot."""
    record = await query.get(bot_id)
    file_id = record.logo_file_id
    if file_id is None:
        raise NotFoundException(
            "Mini App logo not found",
            "mini_app_logo_not_found",
            "mini_app_logo",
            "bot_id",
            bot_id,
        )
    await images.require(bot_id, file_id)
    async with downloads.open(file_id) as download:
        yield download


@router.get("", response_model=APIResponse[MiniAppAppearanceOutput, None])
async def get_appearance(
    bot_id: IdType,
    query: FromDishka[IMiniAppAppearanceReaderService],
) -> APIResponse[MiniAppAppearanceOutput, None]:
    """Read the branding for the bot that issued the Mini App session."""
    record = await query.get(bot_id)
    return APIResponse[MiniAppAppearanceOutput, None].from_data(
        MiniAppAppearanceOutput(
            template=record.template,
            brand_name=record.brand_name,
            tagline=record.tagline,
            accent=record.accent,
            light_background=record.light_background,
            dark_background=record.dark_background,
            has_logo=record.logo_file_id is not None,
        )
    )


@router.get("/logo", response_class=StreamingResponse)
async def get_logo(
    download: Annotated[FileDownload, Depends(open_logo)],
) -> StreamingResponse:
    """Stream the configured logo from its owning image store."""
    return StreamingResponse(
        download.source,
        media_type=download.metadata.mime_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Length": str(download.metadata.size_bytes),
            "X-Content-Type-Options": "nosniff",
        },
    )
