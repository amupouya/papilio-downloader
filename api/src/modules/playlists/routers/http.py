from dataclasses import asdict
from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, HTTPException, Path

from downloader_contracts.playlists import (
    PlaylistAdd,
    PlaylistCreate,
    PlaylistDownload,
    PlaylistMove,
    PlaylistRename,
    PlaylistRetry,
    PlaylistRevision,
    PlaylistView,
)
from src.config.security import authenticated
from src.modules.downloads.app.queries import job_view
from src.modules.downloads.domain.records import Rejected
from src.modules.downloads.interfaces import IDownloadQueries
from src.modules.downloads.public import IDownloadAccess
from src.modules.playlists.domain.records import PlaylistRejected
from src.modules.playlists.interfaces import IPlaylists

router = APIRouter(
    prefix="/internal/playlists", dependencies=[Depends(authenticated)]
)


def failure(error: ValueError) -> HTTPException:
    return HTTPException(
        404 if str(error) == "playlist_not_found" else 409, str(error)
    )


@router.get("/{owner}", response_model=list[PlaylistView])
@inject
async def list_playlists(
    playlists: FromDishka[IPlaylists], owner: int = Path(gt=0)
):
    return [
        PlaylistView.model_validate(asdict(p))
        for p in await playlists.list(owner)
    ]


@router.post("/{owner}", response_model=PlaylistView)
@inject
async def create_playlist(
    body: PlaylistCreate,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        return PlaylistView.model_validate(
            asdict(await playlists.create(owner, body.request_key, body.title))
        )
    except PlaylistRejected as error:
        raise failure(error) from None


@router.get("/{owner}/{id}", response_model=PlaylistView)
@inject
async def get_playlist(
    id: UUID,
    playlists: FromDishka[IPlaylists],
    queries: FromDishka[IDownloadQueries],
    owner: int = Path(gt=0),
):
    try:
        view = PlaylistView.model_validate(
            asdict(await playlists.get(owner, str(id)))
        )
        members = await queries.playlist_members(owner, tuple(view.urls))
        return view.model_copy(update={"members": members})
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post("/{owner}/{id}/add", response_model=PlaylistView)
@inject
async def add(
    body: PlaylistAdd,
    id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        return PlaylistView.model_validate(
            asdict(
                await playlists.add(
                    owner, str(id), body.revision, tuple(body.urls)
                )
            )
        )
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post(
    "/{owner}/{id}/add-library/{item_id}", response_model=PlaylistView
)
@inject
async def add_library_item(
    body: PlaylistRevision,
    id: UUID,
    item_id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        return PlaylistView.model_validate(
            asdict(
                await playlists.add_library_item(
                    owner, str(id), str(item_id), body.revision
                )
            )
        )
    except (PlaylistRejected, Rejected) as error:
        raise failure(error) from None


@router.post("/{owner}/{id}/rename", response_model=PlaylistView)
@inject
async def rename(
    body: PlaylistRename,
    id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        return PlaylistView.model_validate(
            asdict(
                await playlists.rename(
                    owner, str(id), body.revision, body.title
                )
            )
        )
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post("/{owner}/{id}/move", response_model=PlaylistView)
@inject
async def move(
    body: PlaylistMove,
    id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        return PlaylistView.model_validate(
            asdict(
                await playlists.move(
                    owner, str(id), body.revision, body.position, body.target
                )
            )
        )
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post("/{owner}/{id}/remove/{position}", response_model=PlaylistView)
@inject
async def remove(
    body: PlaylistRevision,
    id: UUID,
    position: int,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        return PlaylistView.model_validate(
            asdict(
                await playlists.remove(owner, str(id), body.revision, position)
            )
        )
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post("/{owner}/{id}/delete")
@inject
async def delete(
    body: PlaylistRevision,
    id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        await playlists.delete(owner, str(id), body.revision)
        return {"deleted": True}
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post("/{owner}/{id}/download")
@inject
async def download(
    access: FromDishka[IDownloadAccess],
    body: PlaylistDownload,
    id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        await access.require(owner)
        return job_view(
            await playlists.download(
                owner,
                str(id),
                body.revision,
                body.request_key,
                body.status_message_id,
            )
        )
    except (PlaylistRejected, Rejected) as error:
        raise failure(error) from None


@router.post("/{owner}/{id}/download-new")
@inject
async def download_new(
    access: FromDishka[IDownloadAccess],
    body: PlaylistDownload,
    id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        await access.require(owner)
        return job_view(
            await playlists.download_new(
                owner,
                str(id),
                body.revision,
                body.request_key,
                body.status_message_id,
            )
        )
    except (PlaylistRejected, Rejected) as error:
        raise failure(error) from None


@router.post("/{owner}/retry/{job_id}")
@inject
async def retry_failed(
    access: FromDishka[IDownloadAccess],
    body: PlaylistRetry,
    job_id: UUID,
    playlists: FromDishka[IPlaylists],
    owner: int = Path(gt=0),
):
    try:
        await access.require(owner)
        return job_view(
            await playlists.retry_failed(
                owner, str(job_id), body.request_key, body.status_message_id
            )
        )
    except (PlaylistRejected, Rejected) as error:
        raise failure(error) from None
