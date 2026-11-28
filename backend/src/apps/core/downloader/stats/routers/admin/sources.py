from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.interfaces.sources import IDownloadSourceStats
from ...domain.dtos.sources import DownloadSourceRange
from ..schemas.sources import DownloadSourceStatsOutput

router = APIRouter(
    prefix="/admin/downloader/stats",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.get(
    "/sources", response_model=APIResponse[DownloadSourceStatsOutput, None]
)
async def get_sources(
    query: Annotated[DownloadSourceRange, Query()],
    stats: FromDishka[IDownloadSourceStats],
) -> APIResponse[DownloadSourceStatsOutput, None]:
    """Read the source breakdown independently of the chart interval."""
    sources = await stats.sources(query)
    return APIResponse[DownloadSourceStatsOutput, None].from_data(
        DownloadSourceStatsOutput.from_objs(sources)
    )
