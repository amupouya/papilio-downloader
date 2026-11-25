import re
from urllib.parse import urlsplit

from src.apps.channels.pinterest.search.domain.results.pages import (
    SearchCursor,
)
from src.apps.channels.pinterest.search.infra.http.schemas import PinterestPage
from src.shared.media.search import MediaHit, MediaSearchPage


class PinterestPageMapper:
    @staticmethod
    def page(data: PinterestPage, query: str) -> MediaSearchPage[SearchCursor]:
        """Keep pin identities, thumbnails and the native search bookmark."""
        items: list[MediaHit] = []
        for pin in data.results:
            if (
                pin.id is None
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", pin.id)
                or pin.type not in {None, "pin"}
            ):
                continue
            title = (pin.title or pin.description or "").strip()
            if not title:
                continue
            cover = pin.thumbnail
            if cover is not None:
                target = urlsplit(cover)
                if (
                    target.scheme != "https"
                    or not (target.hostname or "").endswith(".pinimg.com")
                    or target.username is not None
                ):
                    cover = None
            items.append(
                MediaHit(
                    pin.id,
                    title,
                    f"https://www.pinterest.com/pin/{pin.id}/",
                    thumbnail_url=cover,
                )
            )
        bookmark = data.bookmarks[0] if data.bookmarks else None
        cursor = (
            SearchCursor(bookmark, query)
            if bookmark
            and bookmark != "-end-"
            and not bookmark.startswith("Y2JOb25lO")
            else None
        )
        return MediaSearchPage(tuple(items), cursor)
