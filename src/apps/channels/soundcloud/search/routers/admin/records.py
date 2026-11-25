from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException, Query
from papilio.api.responses.envelope import APIResponse
from papilio.core.config import Settings
from pydantic import TypeAdapter

from src.apps.channels.soundcloud.search.app.interfaces.queries import (
    ISoundCloudSearch,
)
from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor,
)
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.shared.http.search import (
    MediaHitOutput,
    SearchContinuation,
    SearchCursorToken,
    SearchPageMeta,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.search import MediaSearchPage, MediaSearchRequest

router = APIRouter(
    prefix="/admin/channels/soundcloud/search",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("downloader"))],
)
tokens = SearchCursorToken(
    "soundcloud", TypeAdapter[SearchCursor](SearchCursor)
)


@router.get("", response_model=APIResponse[MediaHitOutput, SearchPageMeta])
async def first_page(
    query: Annotated[MediaSearchRequest, Query()],
    search: FromDishka[ISoundCloudSearch],
    settings: FromDishka[Settings],
) -> APIResponse[MediaHitOutput, SearchPageMeta]:
    """Search SoundCloud and return one page of results."""
    try:
        page = await search.search(query)
    except MediaSourceError:
        raise HTTPException(502, "SoundCloud search unavailable") from None
    return _output(page, settings)


@router.get(
    "/continuation", response_model=APIResponse[MediaHitOutput, SearchPageMeta]
)
async def next_page(
    cursor: SearchContinuation,
    search: FromDishka[ISoundCloudSearch],
    settings: FromDishka[Settings],
) -> APIResponse[MediaHitOutput, SearchPageMeta]:
    """Continue a search using a cursor issued by this route family."""
    source = tokens.read(cursor, settings)
    try:
        page = await search.next_page(source)
    except MediaSourceError:
        raise HTTPException(502, "SoundCloud search unavailable") from None
    return _output(page, settings)


def _output(
    page: MediaSearchPage[SearchCursor], settings: Settings
) -> APIResponse[MediaHitOutput, SearchPageMeta]:
    return APIResponse[MediaHitOutput, SearchPageMeta](
        success=True,
        data=MediaHitOutput.from_objs(page.items),
        meta=SearchPageMeta(
            next_cursor=tokens.issue(page.next_cursor, settings)
        ),
    )
