from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException, Query
from papilio.api.responses.envelope import APIResponse
from papilio.core.config import Settings
from pydantic import TypeAdapter

from src.apps.channels.youtube.search.app.interfaces.queries import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.errors import YouTubeSearchError
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SearchPage,
)
from src.apps.channels.youtube.search.routers.schemas.records import (
    SearchItemOutput,
)
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.shared.http.search import (
    SearchContinuation,
    SearchCursorToken,
    SearchPageMeta,
)

router = APIRouter(
    prefix="/admin/channels/youtube/search",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)
tokens = SearchCursorToken("youtube", TypeAdapter[SearchCursor](SearchCursor))


@router.get("", response_model=APIResponse[SearchItemOutput, SearchPageMeta])
async def first_page(
    query: Annotated[SearchRequest, Query()],
    search: FromDishka[IYouTubeSearch],
    settings: FromDishka[Settings],
) -> APIResponse[SearchItemOutput, SearchPageMeta]:
    """Search YouTube and return one page of results."""
    try:
        page = await search.search(query)
    except YouTubeSearchError:
        raise HTTPException(502, "YouTube search unavailable") from None
    return _output(page, settings)


@router.get(
    "/continuation",
    response_model=APIResponse[SearchItemOutput, SearchPageMeta],
)
async def next_page(
    cursor: SearchContinuation,
    search: FromDishka[IYouTubeSearch],
    settings: FromDishka[Settings],
) -> APIResponse[SearchItemOutput, SearchPageMeta]:
    """Continue a search using a cursor issued by this route family."""
    source = tokens.read(cursor, settings)
    try:
        page = await search.next_page(source)
    except YouTubeSearchError:
        raise HTTPException(502, "YouTube search unavailable") from None
    return _output(page, settings)


def _output(
    page: SearchPage, settings: Settings
) -> APIResponse[SearchItemOutput, SearchPageMeta]:
    return APIResponse[SearchItemOutput, SearchPageMeta](
        success=True,
        data=SearchItemOutput.from_objs(page.items),
        meta=SearchPageMeta(
            next_cursor=tokens.issue(page.next_cursor, settings)
        ),
    )
