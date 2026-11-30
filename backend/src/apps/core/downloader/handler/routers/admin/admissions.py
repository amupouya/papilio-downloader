from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.errors.exceptions import ValidationException

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.routers.schemas.jobs import (
    DownloadAcceptedOutput,
    DownloadSubmissionOutput,
)
from src.apps.core.downloader.links.domain.errors import LinkError

router = APIRouter(
    prefix="/admin/downloader/jobs",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.post(
    "",
    status_code=202,
    response_model=APIResponse[DownloadAcceptedOutput, None],
)
async def post_job(
    data: DownloadRequest,
    handler: FromDishka[IDownloadJobAdmission],
) -> APIResponse[DownloadAcceptedOutput, None]:
    """Commit one job and pass it to the broker without waiting for an ACK."""
    try:
        download_id = await handler.submit(data)
    except (LinkError, DownloadRouteError) as error:
        raise ValidationException.get_invalid_input(
            [ValidationException("Invalid download link", str(error), ["url"])]
        ) from None
    return APIResponse[DownloadAcceptedOutput, None].from_data(
        DownloadAcceptedOutput(id=download_id)
    )


@router.post(
    "/text",
    status_code=202,
    response_model=APIResponse[DownloadSubmissionOutput, None],
)
async def post_text(
    data: DownloadTextRequest,
    response: Response,
    handler: FromDishka[IDownloadJobAdmission],
) -> APIResponse[DownloadSubmissionOutput, None]:
    """Register text links independently and preserve their original order."""
    try:
        submissions = await handler.submit_text(data)
    except LinkError as error:
        raise ValidationException.get_invalid_input(
            [
                ValidationException(
                    "Invalid download text", str(error), ["text"]
                )
            ]
        ) from None
    output = DownloadSubmissionOutput.from_objs(submissions)
    if any(item.download_id is not None for item in submissions):
        result = APIResponse[DownloadSubmissionOutput, None].from_data(output)
    else:
        response.status_code = 400
        result = APIResponse[DownloadSubmissionOutput, None](
            success=False,
            message_code="no_accepted_download_links",
            data=output,
        )
    return result
