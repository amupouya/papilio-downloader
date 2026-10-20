from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends

from downloader_contracts.music import MusicResults, MusicSearch
from src.config.security import authenticated
from src.modules.music_search.interfaces import IMusicSearch

router = APIRouter(
    prefix="/internal/music", dependencies=[Depends(authenticated)]
)


@router.post("/search", response_model=MusicResults)
@inject
async def search(body: MusicSearch, music: FromDishka[IMusicSearch]):
    return await music.search(body.query)
