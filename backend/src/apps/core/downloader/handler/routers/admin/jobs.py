from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query, Response
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.errors.exceptions import ConflictException
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobPage,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.errors import job_not_found
from src.apps.core.downloader.handler.domain.models.work import DownloadJobView
from src.apps.core.downloader.handler.routers.schemas.jobs import (
    DownloadAcceptedOutput,
    DownloadJobOutput,
    DownloadJobSummaryOutput,
    OwnedJobBatch,
)
from src.shared.http.filters import ChoiceFilter, ListMeta, LookupFilter

router = APIRouter(
    prefix="/admin/downloader/jobs",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.get("", response_model=APIResponse[DownloadJobSummaryOutput, ListMeta])
async def get_jobs(
    query: Annotated[DownloadJobPage, Query()],
    jobs: FromDishka[IDownloadJobStatus],
) -> APIResponse[DownloadJobSummaryOutput, ListMeta]:
    """Read one profile's recent jobs and a native pagination count."""
    page = await jobs.list_owned(query)
    return APIResponse[DownloadJobSummaryOutput, ListMeta](
        success=True,
        data=DownloadJobSummaryOutput.from_objs(page.items),
        meta=ListMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[
                LookupFilter(
                    key="profile_id",
                    title="Profile id",
                    endpoint="/admin/bot-users",
                    value_key="id",
                    label_key="id",
                ),
                ChoiceFilter.enum("status", "Status", DownloadStatus),
            ],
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
