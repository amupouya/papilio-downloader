from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, HTTPException

from downloader_contracts.api import Admission, JobView
from src.config.security import authenticated
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.domain.records import Rejected

router = APIRouter(prefix="/internal", dependencies=[Depends(authenticated)])


@router.post("/jobs", response_model=JobView)
@inject
async def admit(body: Admission, commands: FromDishka[Commands]):
    try:
        job = await commands.admit(body.owner_id, body.request_key, body.url)
    except Rejected as error:
        raise HTTPException(409, str(error)) from None
    return JobView.model_validate({"id": job.id, "status": job.status})


@router.get("/jobs/{owner}", response_model=list[JobView])
@inject
async def jobs(owner: int, commands: FromDishka[Commands]):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    return [
        JobView.model_validate(
            {
                "id": job.id,
                "status": job.status,
                "bytes": job.bytes,
                "error": job.error,
            }
        )
        for job in await commands.jobs(owner)
    ]


@router.get("/usage/{owner}")
@inject
async def usage(owner: int, commands: FromDishka[Commands]):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    return await commands.usage(owner)


@router.post("/jobs/{owner}/{id}/cancel")
@inject
async def cancel(owner: int, id: UUID, commands: FromDishka[Commands]):
    try:
        return {"status": await commands.cancel(owner, str(id))}
    except Rejected as error:
        raise HTTPException(409, str(error)) from None
