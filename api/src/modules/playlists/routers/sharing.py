from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, HTTPException, Path

from downloader_contracts.api import JobView
from downloader_contracts.playlists import (
    PlaylistAdd,
    PlaylistDownload,
    PlaylistShareUpdate,
    PlaylistShareView,
    SharedPlaylistView,
)
from src.config.security import authenticated
from src.modules.downloads.domain.records import Rejected
from src.modules.downloads.public import IDownloadAccess
from src.modules.playlists.app.sharing import IPlaylistSharing
from src.modules.playlists.domain.records import PlaylistRejected

router = APIRouter(prefix="/internal", dependencies=[Depends(authenticated)])


def failure(error: ValueError) -> HTTPException:
    return HTTPException(
        404 if str(error) == "playlist_not_found" else 409, str(error)
    )


@router.post("/playlist-shares/{owner}/{id}", response_model=PlaylistShareView)
@inject
async def publish(
    body: PlaylistShareUpdate,
    id: UUID,
    sharing: FromDishka[IPlaylistSharing],
    owner: int = Path(gt=0),
):
    try:
        result = await sharing.publish(owner, str(id), body)
        return result
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post("/playlist-shares/{owner}/{id}/revoke")
@inject
async def revoke(
    id: UUID,
    sharing: FromDishka[IPlaylistSharing],
    owner: int = Path(gt=0),
):
    try:
        await sharing.revoke(owner, str(id))
        return {"revoked": True}
    except PlaylistRejected as error:
        raise failure(error) from None


@router.get(
    "/shared-playlists/{actor}/{token}", response_model=SharedPlaylistView
)
@inject
async def view(
    sharing: FromDishka[IPlaylistSharing],
    actor: int = Path(gt=0),
    token: str = Path(min_length=32, max_length=32, pattern="^[0-9a-f]{32}$"),
):
    try:
        result = await sharing.view(actor, token)
        return result
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post(
    "/shared-playlists/{actor}/{token}/add", response_model=SharedPlaylistView
)
@inject
async def add(
    body: PlaylistAdd,
    sharing: FromDishka[IPlaylistSharing],
    actor: int = Path(gt=0),
    token: str = Path(min_length=32, max_length=32, pattern="^[0-9a-f]{32}$"),
):
    try:
        result = await sharing.add(
            actor, token, body.revision, tuple(body.urls)
        )
        return result
    except PlaylistRejected as error:
        raise failure(error) from None


@router.post("/shared-playlists/{actor}/{token}/download")
@inject
async def download(
    access: FromDishka[IDownloadAccess],
    body: PlaylistDownload,
    sharing: FromDishka[IPlaylistSharing],
    actor: int = Path(gt=0),
    token: str = Path(min_length=32, max_length=32, pattern="^[0-9a-f]{32}$"),
):
    try:
        await access.require(actor)
        result = await sharing.download(
            actor,
            token,
            body.revision,
            body.request_key,
            body.status_message_id,
        )
        return JobView.model_validate(
            {
                "id": result.id,
                "status": result.status,
                "bytes": result.bytes,
                "error": result.error,
                "filename": result.filename,
                "source_url": result.source_url,
                "status_message_id": result.status_message_id,
                "cancel_requested": result.cancel_requested,
                "sent_items": result.sent_items,
                "progress": {
                    "bytes": result.bytes,
                    "percent": result.progress_percent,
                    "basis": result.progress_basis,
                    "completed_items": result.completed_items,
                    "total_items": result.total_items,
                },
            }
        )
    except (PlaylistRejected, Rejected) as error:
        raise failure(error) from None
