from src.apps.channels.youtube.search.domain.errors import YouTubeSearchError
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SearchPage,
    SourcePage,
)


def search_page(
    source: SourcePage, previous: SearchCursor | None
) -> SearchPage:
    """Preserve the source order and issue a validated continuation cursor."""
    cursor = None
    token = source.continuation
    if token is not None:
        if previous is not None and token == previous.token:
            raise YouTubeSearchError("repeated_search_cursor")
        version = (
            previous.client_version if previous else source.client_version
        )
        if version is None:
            raise YouTubeSearchError("invalid_search_response")
        visitor = source.visitor_data
        if visitor is None and previous is not None:
            visitor = previous.visitor_data
        cursor = SearchCursor(
            token=token, client_version=version, visitor_data=visitor
        )
    return SearchPage(items=source.items, next_cursor=cursor)
