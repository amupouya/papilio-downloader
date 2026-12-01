"""Upload content and register its file."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query, Request
from papilio.api.responses.envelope import APIResponse
from papilio.core.config import StorageConfig

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.storage.files.app.helper.urls import FILE_ROUTE
from src.apps.core.storage.files.app.interfaces.uploads import IFileUpload
from src.apps.core.storage.files.routers.schemas.files import (
    FileOutput,
    FileUploadInput,
)
from src.apps.core.storage.files.routers.streams import RequestBodyStream

router = APIRouter(
    prefix=FILE_ROUTE,
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("storage"))],
)


@router.post(
    "",
    response_model=APIResponse[FileOutput, None],
    status_code=201,
)
async def post_file(
    request: Request,
    data: Annotated[FileUploadInput, Query()],
    uploads: FromDishka[IFileUpload],
    config: FromDishka[StorageConfig],
) -> APIResponse[FileOutput, None]:
    """Stream a raw body into the configured local/S3 upload workflow.

    Args:
        request: Binary body; no full-body buffering or multipart parsing.
        data: Original name and declared MIME supplied in query parameters.
        uploads: Existing APP streaming/deduplication coordinator.
        config: Native byte limit for this management API. Business consumers
            may use their own routes, authorization, MIME and size policies.
    Returns:
        Committed logical metadata; location and credentials stay private.
    Raises:
        HTTPException: Actual body exceeds storage.max_file_size (413).
        Exception: Existing app validation, configuration and conflicts retain
            their native HTTP meanings; client disconnection propagates.
    """
    async with RequestBodyStream(
        request.stream(), max_bytes=config.max_file_size
    ) as source:
        result = await uploads.upload(
            source, data, max_bytes=config.max_file_size
        )
    output = FileOutput.from_obj(result.file)
    return APIResponse[FileOutput, None].from_data(output)
