from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query, Response
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.errors.exceptions import ConflictException, NotFoundException
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadHandler,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobPage,
)
from src.apps.core.downloader.handler.domain.errors import (
    DownloadPublicationError,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    DownloadJobView,
)
from src.apps.core.downloader.handler.routers.schemas.jobs import (
    DownloadAcceptedOutput,
    DownloadJobOutput,
    DownloadJobSummaryOutput,
    OwnedJobBatch,
)

router = APIRouter(
    prefix="/admin/downloader/jobs",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.get(
    "", response_model=APIResponse[DownloadJobSummaryOutput, PagerMeta]
)
async def get_jobs(
    query: Annotated[DownloadJobPage, Query()],
    jobs: FromDishka[IDownloadJobStatus],
) -> APIResponse[DownloadJobSummaryOutput, PagerMeta]:
    """Read one profile's recent jobs and a native pagination count."""
    page = await jobs.list_owned(query)
    return APIResponse[DownloadJobSummaryOutput, PagerMeta](
        success=True,
        data=DownloadJobSummaryOutput.from_objs(page.items),
        meta=PagerMeta.from_total(
            query.page, query.per_page, page.total_items
        ),
    )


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
    response: Response,
    handler: FromDishka[IDownloadHandler],
    jobs: FromDishka[IDownloadJobStatus],
) -> APIResponse[DownloadAcceptedOutput, None]:
    """Republish an existing ready job without creating a second identity."""
    try:
        queued = await handler.enqueue_ready(profile_id, id)
    except DownloadPublicationError as error:
        response.status_code = 503
        return APIResponse[DownloadAcceptedOutput, None](
            success=False,
            message_code=str(error),
            data=DownloadAcceptedOutput(id=id, queued=False),
        )
    if not queued:
        await _raise_not_ready(jobs, profile_id, id)
    return APIResponse[DownloadAcceptedOutput, None].from_data(
        DownloadAcceptedOutput(id=id, queued=True)
    )


@router.delete("/{id:int}/queue", status_code=204, response_class=Response)
async def delete_queue(
    id: IdType,
    profile_id: IdType,
    handler: FromDishka[IDownloadHandler],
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
        raise NotFoundException(
            message="Download job not found",
            message_code="download_job_not_found",
            entity="download_job",
            identifier="id",
            identifier_value=id,
        )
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
