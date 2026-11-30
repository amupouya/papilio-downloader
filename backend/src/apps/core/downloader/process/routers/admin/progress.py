from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.core.downloader.process.app.interfaces.access import (
    IProcessAccess,
)
from src.apps.core.downloader.process.app.interfaces.progress_reader import (
    IProgressReaderService,
)
from src.apps.core.downloader.process.routers.schemas.progress import (
    AdminProcessOutput,
    ProcessAccessOutput,
)

router = APIRouter(
    prefix="/admin/downloader/jobs",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)


@router.get(
    "/{id:int}/process", response_model=APIResponse[AdminProcessOutput, None]
)
async def get_process(
    id: IdType,
    profile_id: IdType,
    response: Response,
    process: FromDishka[IProgressReaderService],
) -> APIResponse[AdminProcessOutput, None]:
    """Read live transfer counters and the administrative job outcome."""
    view = await process.admin(profile_id, id)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[AdminProcessOutput, None].from_data(
        AdminProcessOutput.from_obj(view)
    )


@router.post(
    "/{id:int}/process/access",
    response_model=APIResponse[ProcessAccessOutput, None],
)
async def post_process_access(
    id: IdType,
    profile_id: IdType,
    response: Response,
    access: FromDishka[IProcessAccess],
) -> APIResponse[ProcessAccessOutput, None]:
    """Issue a short-lived grant for one user's download progress."""
    grant = await access.issue(profile_id, id)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[ProcessAccessOutput, None].from_data(
        ProcessAccessOutput.from_obj(grant)
    )
