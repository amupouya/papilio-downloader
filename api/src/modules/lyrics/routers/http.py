from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends

from downloader_contracts.music import LyricsQuery, LyricsView
from src.config.security import authenticated
from src.modules.lyrics.interfaces import ILyrics

router = APIRouter(
    prefix="/internal/music", dependencies=[Depends(authenticated)]
)


@router.post("/lyrics", response_model=LyricsView)
@inject
async def lyrics(body: LyricsQuery, provider: FromDishka[ILyrics]):
    return await provider.get(body)
