from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query, Response
from papilio.api.responses.envelope import APIResponse
from papilio.errors.exceptions import ConflictException, ValidationException
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.links.domain.errors import LinkError
from src.downloads.data import DownloadJobView
from src.downloads.errors import job_not_found
from src.downloads.inputs import (
    DownloadJobPage,
    DownloadRequest,
    DownloadTextRequest,
)
from src.downloads.interfaces import IDownloadJobAdmission, IDownloadJobStatus
from src.downloads.resp import (
    DownloadAcceptedOutput,
    DownloadJobMeta,
    DownloadJobOutput,
    DownloadJobSummaryOutput,
    DownloadSubmissionOutput,
    OwnedJobBatch,
)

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


@router.get("/batch", response_model=APIResponse[DownloadJobOutput, None])
async def get_jobs_batch(
    query: Annotated[OwnedJobBatch, Query()],
    jobs: FromDishka[IDownloadJobStatus],
) -> APIResponse[DownloadJobOutput, None]:
    """Read a bounded set once without returning another profile's jobs."""
    found = await jobs.find_owned_batch(query.profile_id, query)
    return APIResponse[DownloadJobOutput, None].from_data(
        DownloadJobOutput.from_objs(found)
    )


@router.get("/{id:int}", response_model=APIResponse[DownloadJobOutput, None])
async def get_job(
    id: IdType, profile_id: IdType, jobs: FromDishka[IDownloadJobStatus]
) -> APIResponse[DownloadJobOutput, None]:
    """Read status and ordered file outcomes without revealing source URLs."""
    job = await _require_job(jobs, profile_id, id)
    return APIResponse[DownloadJobOutput, None].from_data(
        DownloadJobOutput.from_obj(job)
    )


@router.post(
    "/{id:int}/queue",
    status_code=202,
    response_model=APIResponse[DownloadAcceptedOutput, None],
)
async def post_queue(
    id: IdType,
    profile_id: IdType,
    handler: FromDishka[IDownloadJobAdmission],
    jobs: FromDishka[IDownloadJobStatus],
) -> APIResponse[DownloadAcceptedOutput, None]:
    """Accept forwarding for an existing job without creating another."""
    if not await handler.enqueue_ready(profile_id, id):
        await _raise_not_ready(jobs, profile_id, id)
    return APIResponse[DownloadAcceptedOutput, None].from_data(
        DownloadAcceptedOutput(id=id)
    )


@router.delete("/{id:int}/queue", status_code=204, response_class=Response)
async def delete_queue(
    id: IdType,
    profile_id: IdType,
    handler: FromDishka[IDownloadJobAdmission],
    jobs: FromDishka[IDownloadJobStatus],
) -> None:
    """Cancel a ready job without interrupting an already claimed transfer."""
    if not await handler.cancel_ready(profile_id, id):
        await _raise_not_ready(jobs, profile_id, id)


async def _require_job(
    jobs: IDownloadJobStatus, profile_id: int, id: int
) -> DownloadJobView:
    result = await jobs.find_owned(profile_id, id)
    if result is None:
        raise job_not_found(id)
    return result


async def _raise_not_ready(
    jobs: IDownloadJobStatus, profile_id: int, id: int
) -> None:
    job = await _require_job(jobs, profile_id, id)
    raise ConflictException(
        message="Download job is no longer ready",
        message_code="download_job_not_ready",
        unique_dict={"id": id, "status": job.status.value},
    )


"""List download jobs within a single bot user profile."""


user_router = APIRouter(
    prefix="/admin/bot-users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@user_router.get(
    "/{profile_id:int}/downloads",
    response_model=APIResponse[DownloadJobSummaryOutput, DownloadJobMeta],
)
async def get_downloads(
    profile_id: IdType,
    query: Annotated[DownloadJobPage, Query()],
    jobs: FromDishka[IDownloadJobStatus],
) -> APIResponse[DownloadJobSummaryOutput, DownloadJobMeta]:
    """Read recent jobs and filter choices for the selected profile."""
    page = await jobs.list_owned(profile_id, query)
    return APIResponse[DownloadJobSummaryOutput, DownloadJobMeta](
        success=True,
        data=DownloadJobSummaryOutput.from_objs(page.items),
        meta=DownloadJobMeta.from_page(query, page),
    )
