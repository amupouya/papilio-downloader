from src.apps.channels.youtube.search.domain.enums.failure import SearchFailure
from src.apps.channels.youtube.search.domain.models.pages import (
    SearchCursor,
    SearchPage,
    SourcePage,
)


class SearchPagination:
    @staticmethod
    def page(
        source: SourcePage | SearchFailure, *, previous: SearchCursor | None
    ) -> SearchPage | SearchFailure:
        """Preserve provider order and validate continuation before issuing it.

        Args:
            source: Provider results or the adapter's typed failure.
            previous: Cursor on the previous page, when continuing.
        Returns:
            A page that can be empty, or the precise failure.
        """
        if isinstance(source, SearchFailure):
            result: SearchPage | SearchFailure = source
        elif source.continuation is None:
            result = SearchPage(items=source.items, next_cursor=None)
        elif previous is not None and source.continuation == previous.token:
            result = SearchFailure.REPEATED_CURSOR
        else:
            version = (
                previous.client_version if previous else source.client_version
            )
            if version is None:
                result = SearchFailure.INVALID_RESPONSE
            else:
                visitor = source.visitor_data
                if visitor is None and previous is not None:
                    visitor = previous.visitor_data
                cursor = SearchCursor(
                    token=source.continuation,
                    client_version=version,
                    visitor_data=visitor,
                )
                result = SearchPage(items=source.items, next_cursor=cursor)
        return result
