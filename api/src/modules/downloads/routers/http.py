from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, HTTPException, Query

from downloader_contracts.access import DownloadAccessView
from downloader_contracts.api import (
    Admission,
    JobPage,
    JobView,
    LibraryPage,
    ReplayRequest,
    SourceReport,
)
from src.config.security import authenticated
from src.modules.downloads.app.queries import job_view
from src.modules.downloads.domain.records import Rejected
from src.modules.downloads.interfaces import (
    IDownloadAccess,
    IDownloadCommands,
    IDownloadQueries,
)

router = APIRouter(prefix="/internal", dependencies=[Depends(authenticated)])


@router.get("/reports/sources/{owner}", response_model=SourceReport)
@inject
async def source_report(owner: int, queries: FromDishka[IDownloadQueries]):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    return await queries.source_report(owner)


@router.get("/history/{owner}", response_model=JobPage)
@inject
async def history(
    owner: int,
    queries: FromDishka[IDownloadQueries],
    offset: int = Query(default=0, ge=0, le=1_000_000),
):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    page = await queries.page(owner, offset)
    return page


@router.post("/jobs", response_model=JobView)
@inject
async def admit(
    body: Admission,
    commands: FromDishka[IDownloadCommands],
    access: FromDishka[IDownloadAccess],
):
    try:
        await access.require(body.owner_id)
        job = await commands.admit(
            body.owner_id,
            body.request_key,
            body.url,
            body.status_message_id,
            body.profile,
        )
    except Rejected as error:
        raise HTTPException(409, str(error)) from None
    return job_view(job)


@router.get("/jobs/{owner}", response_model=list[JobView])
@inject
async def jobs(owner: int, queries: FromDishka[IDownloadQueries]):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    records = await queries.jobs(owner)
    return [job_view(job) for job in records]


@router.get("/library/{owner}", response_model=LibraryPage)
@inject
async def library(
    owner: int,
    queries: FromDishka[IDownloadQueries],
    term: str = Query(default="", max_length=80),
    offset: int = Query(default=0, ge=0, le=1_000_000),
):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    return await queries.library(owner, term, offset)


@router.post("/library/{owner}/{id}/replay", response_model=JobView)
@inject
async def replay(
    owner: int,
    id: UUID,
    body: ReplayRequest,
    commands: FromDishka[IDownloadCommands],
    access: FromDishka[IDownloadAccess],
):
    try:
        await access.require(owner)
        job = await commands.replay(
            owner, str(id), body.request_key, body.status_message_id
        )
    except Rejected as error:
        status = 409 if str(error) == "idempotency_conflict" else 404
        raise HTTPException(status, str(error)) from None
    return job_view(job)


@router.get("/jobs/{owner}/{id}", response_model=JobView)
@inject
async def get_job(owner: int, id: UUID, queries: FromDishka[IDownloadQueries]):
    try:
        job = await queries.get(owner, str(id))
    except Rejected:
        raise HTTPException(404, "not_found") from None
    return job_view(job)


@router.get("/usage/{owner}")
@inject
async def usage(owner: int, queries: FromDishka[IDownloadQueries]):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    result = await queries.usage(owner)
    return result


@router.post("/jobs/{owner}/{id}/cancel")
@inject
async def cancel(
    owner: int, id: UUID, commands: FromDishka[IDownloadCommands]
):
    try:
        return {"status": await commands.cancel(owner, str(id))}
    except Rejected as error:
        raise HTTPException(409, str(error)) from None


@router.get("/media/{owner}/{id}")
@inject
async def media_details(
    owner: int,
    id: UUID,
    queries: FromDishka[IDownloadQueries],
    index: int = Query(default=-1, ge=-1, le=49),
):
    try:
        media = await queries.media(owner, str(id), index)
    except Rejected:
        raise HTTPException(404, "not_found") from None
    if media is None:
        raise HTTPException(404, "not_found")
    # Artwork is sent with the file, never needed in the text details response.
    return {k: v for k, v in media.items() if k != "cover_jpeg"}


@router.get("/download-access/{owner}", response_model=DownloadAccessView)
@inject
async def download_access(owner: int, access: FromDishka[IDownloadAccess]):
    if owner <= 0:
        raise HTTPException(422, "invalid_owner")
    return await access.check(owner)
