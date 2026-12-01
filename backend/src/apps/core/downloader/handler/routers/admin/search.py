"""List download jobs within a single bot user profile."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobPage,
)
from src.apps.core.downloader.handler.routers.schemas.jobs import (
    DownloadJobMeta,
    DownloadJobSummaryOutput,
)

router = APIRouter(
    prefix="/admin/bot-users",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.get(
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
