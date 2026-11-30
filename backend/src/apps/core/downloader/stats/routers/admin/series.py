from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.stats.domain.dtos.series import (
    DownloadStatsRange,
)

from ...app.interfaces.reads import IDownloadStats
from ..schemas.series import (
    DownloadStatsMeta,
    DownloadStatsPointOutput,
    DownloadStatsTotalsOutput,
)

router = APIRouter(
    prefix="/admin/downloader/stats",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.get(
    "/series",
    response_model=APIResponse[DownloadStatsPointOutput, DownloadStatsMeta],
)
async def get_series(
    query: Annotated[DownloadStatsRange, Query()],
    stats: FromDishka[IDownloadStats],
) -> APIResponse[DownloadStatsPointOutput, DownloadStatsMeta]:
    """Read technical download observations, not user delivery totals."""
    report = await stats.series(query)
    return APIResponse[DownloadStatsPointOutput, DownloadStatsMeta](
        success=True,
        data=DownloadStatsPointOutput.from_objs(report.points),
        meta=DownloadStatsMeta(
            from_at=query.from_at,
            to_at=query.to_at,
            bucket=query.bucket,
            channel=query.channel,
            totals=DownloadStatsTotalsOutput.from_obj(report.totals),
        ),
    )
