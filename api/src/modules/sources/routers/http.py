from fastapi import APIRouter, Depends, HTTPException

from downloader_contracts.quality import MediaOptions, MediaOptionsRequest
from src.config.security import authenticated
from src.modules.sources.domain.profiles import media_options

router = APIRouter(
    prefix="/internal/sources", dependencies=[Depends(authenticated)]
)


@router.post("/media-options", response_model=MediaOptions)
async def options(body: MediaOptionsRequest):
    try:
        return media_options(body.url)
    except ValueError:
        raise HTTPException(409, "unsafe_url") from None
