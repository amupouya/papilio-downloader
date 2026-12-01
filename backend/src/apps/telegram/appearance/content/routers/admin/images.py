from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from papilio.api.responses.envelope import APIResponse
from papilio.core.config import StorageConfig
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.storage.files.domain.models.downloads import FileDownload
from src.apps.core.storage.files.routers.streams import RequestBodyStream
from src.apps.telegram.appearance.content.app.helper.images import ImagePath
from src.apps.telegram.appearance.content.domain.dtos.types import IMAGE_ROUTE

from ...app.services.uploads import TelegramImageUpload
from ...domain.dtos.images import MAX_PHOTO_BYTES, TelegramImageInput
from ..dependencies.images import open_image
from ..schemas.outputs import TelegramImageOutput

router = APIRouter(
    prefix=IMAGE_ROUTE,
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("telegram"))],
)


@router.post(
    "", status_code=201, response_model=APIResponse[TelegramImageOutput, None]
)
async def post_image(
    request: Request,
    bot_id: IdType,
    data: Annotated[TelegramImageInput, Query()],
    uploads: FromDishka[TelegramImageUpload],
    config: FromDishka[StorageConfig],
) -> APIResponse[TelegramImageOutput, None]:
    """Accept original image bytes and return a private, bot-owned path."""
    limit = min(config.max_file_size, MAX_PHOTO_BYTES)
    async with RequestBodyStream(request.stream(), max_bytes=limit) as source:
        uploaded = await uploads.upload(bot_id, source, data, limit=limit)
    return APIResponse[TelegramImageOutput, None].from_data(
        TelegramImageOutput(path=ImagePath.format(uploaded))
    )


@router.get("/{file_id:int}", response_class=StreamingResponse)
async def get_image(
    download: Annotated[FileDownload, Depends(open_image)],
) -> StreamingResponse:
    """Preview a verified image without exposing underlying storage access."""
    return StreamingResponse(
        download.source,
        media_type=download.metadata.mime_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Length": str(download.metadata.size_bytes),
            "X-Content-Type-Options": "nosniff",
        },
    )
