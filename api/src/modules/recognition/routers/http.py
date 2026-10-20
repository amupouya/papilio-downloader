from uuid import UUID, uuid4

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request

from downloader_contracts.api import ReplayRequest
from downloader_contracts.music import (
    MusicSourceCreate,
    RecognitionCreate,
    RecognitionView,
)
from src.config.security import authenticated
from src.modules.downloads.interfaces import IDownloadQueries
from src.modules.recognition.app.views import recognition_view
from src.modules.recognition.domain.records import RecognitionRejected
from src.modules.recognition.interfaces import IRecognition
from src.modules.storage.interfaces import IRecognitionInputs

router = APIRouter(
    prefix="/internal/recognition", dependencies=[Depends(authenticated)]
)


@router.post("/{owner}/sources", response_model=RecognitionView)
@inject
async def search_sources(
    body: MusicSourceCreate,
    recognition: FromDishka[IRecognition],
    owner: int = Path(gt=0),
):
    try:
        value = await recognition.search_sources(
            owner, body.request_key, body.query, body.status_message_id
        )
        return recognition_view(value)
    except RecognitionRejected as error:
        raise HTTPException(409, str(error)) from None


@router.post("/{owner}/upload", response_model=RecognitionView)
@inject
async def upload(
    request: Request,
    recognition: FromDishka[IRecognition],
    inputs: FromDishka[IRecognitionInputs],
    owner: int = Path(gt=0),
    key: str = Query(min_length=1, max_length=100),
    message_id: int | None = Query(default=None, gt=0),
):
    id = str(uuid4())
    try:
        digest = await inputs.write(owner, id, request.stream())
        value = await recognition.create_upload(
            owner, key, id, digest, message_id
        )
        if value.input_value != id:
            await inputs.remove(owner, id)
        return recognition_view(value)
    except (ValueError, TimeoutError) as error:
        await inputs.remove(owner, id)
        raise HTTPException(
            409,
            str(error) if isinstance(error, ValueError) else "upload_timeout",
        ) from None


@router.post("/{owner}", response_model=RecognitionView)
@inject
async def create(
    body: RecognitionCreate,
    recognition: FromDishka[IRecognition],
    owner: int = Path(gt=0),
):
    try:
        return recognition_view(
            await recognition.create(
                owner, body.request_key, body.url, body.status_message_id
            )
        )
    except ValueError as error:
        raise HTTPException(
            409,
            str(error)
            if isinstance(error, RecognitionRejected)
            else "unsafe_url",
        ) from None


@router.get("/{owner}/{id}", response_model=RecognitionView)
@inject
async def get(
    id: UUID, recognition: FromDishka[IRecognition], owner: int = Path(gt=0)
):
    try:
        return recognition_view(await recognition.get(owner, str(id)))
    except RecognitionRejected:
        raise HTTPException(404, "not_found") from None


@router.post("/{owner}/from-job/{job}", response_model=RecognitionView)
@inject
async def from_job(
    job: UUID,
    body: ReplayRequest,
    queries: FromDishka[IDownloadQueries],
    recognition: FromDishka[IRecognition],
    owner: int = Path(gt=0),
):
    try:
        value = await queries.get(owner, str(job))
        result = await recognition.create(
            owner, body.request_key, value.url, body.status_message_id
        )
        return recognition_view(result)
    except ValueError:
        raise HTTPException(404, "not_found") from None
