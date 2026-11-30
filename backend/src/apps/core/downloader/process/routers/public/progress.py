from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.downloader.process.app.interfaces.access import (
    IProcessAccess,
)
from src.apps.core.downloader.process.app.interfaces.progress_reader import (
    IProgressReaderService,
)
from src.apps.core.downloader.process.routers.schemas.progress import (
    PublicProcessOutput,
)

router = APIRouter(prefix="/downloader/jobs", route_class=DishkaRoute)


@router.get(
    "/{id:int}/process", response_model=APIResponse[PublicProcessOutput, None]
)
async def get_public_process(
    id: IdType,
    response: Response,
    credentials: Annotated[
        HTTPAuthorizationCredentials, Depends(HTTPBearer())
    ],
    access: FromDishka[IProcessAccess],
    process: FromDishka[IProgressReaderService],
) -> APIResponse[PublicProcessOutput, None]:
    """Return only the signed job's user-facing status and ETA."""
    profile_id = await access.verify(id, credentials.credentials)
    view = await process.public(profile_id, id)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[PublicProcessOutput, None].from_data(
        PublicProcessOutput.from_obj(view)
    )
