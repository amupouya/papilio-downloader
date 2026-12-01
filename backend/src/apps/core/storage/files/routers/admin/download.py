"""Stream stored file content."""

from typing import Annotated
from urllib.parse import quote

from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.storage.files.app.helper.urls import FILE_ROUTE
from src.apps.core.storage.files.domain.models.downloads import FileDownload
from src.apps.core.storage.files.routers.dependencies.download import (
    file_download,
)

router = APIRouter(
    prefix=FILE_ROUTE,
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("storage"))],
)


@router.get("/{id}/content", response_class=StreamingResponse)
async def get_file_content(
    download: Annotated[FileDownload, Depends(file_download)],
) -> StreamingResponse:
    """Download an authorized logical file from its recorded location.

    Args:
        download: Opened by the native yield dependency before headers; its
            stream remains owned until response completion or cancellation.
    Returns:
        Bounded attachment stream with recorded MIME and actual byte length.
        No storage path, S3 configuration or credentials are exposed.
    """
    metadata = download.metadata
    filename = quote(metadata.original_name, safe="")
    response = StreamingResponse(
        download.source,
        media_type=metadata.mime_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Length": str(metadata.size_bytes),
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
            "X-Content-Type-Options": "nosniff",
        },
    )
    return response
