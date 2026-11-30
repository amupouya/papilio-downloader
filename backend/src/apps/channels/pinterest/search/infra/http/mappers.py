import re
from urllib.parse import urlsplit

from src.apps.channels.pinterest.search.domain.results.pages import (
    SearchCursor,
)
from src.apps.channels.pinterest.search.infra.http.schemas import (
    Pin,
    PinterestPage,
)
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.media.search import MediaHit, MediaSearchPage


class PinterestPageMapper:
    @staticmethod
    def image(url: str | None) -> str | None:
        """Permit HTTPS original-image addresses on Pinterest's media host."""
        image = None
        if url:
            try:
                target = urlsplit(url)
                if (
                    target.scheme == "https"
                    and target.hostname == "i.pinimg.com"
                    and target.port in (None, 443)
                    and target.username is None
                    and target.path.startswith("/originals/")
                ):
                    image = url
            except ValueError:
                pass
        return image

    @staticmethod
    def link(pin: Pin, identity: str, image: str | None) -> str | None:
        """Select a pin page or the original of one public photo."""
        link = None
        story = pin.story_pin_data
        if re.fullmatch(r"[A-Za-z0-9_-]{1,48}", identity):
            link = f"https://www.pinterest.com/pin/{identity}/"
        elif (
            re.fullmatch(r"e1_[A-Za-z0-9_-]{1,125}", identity)
            and pin.videos is None
            and pin.carousel_data is None
            and (
                (story is None and pin.story_pin_data_id is None)
                or (
                    story is not None
                    and story.page_count == 1
                    and story.static_page_count == 1
                )
            )
        ):
            link = image
        return link

    @classmethod
    def page(
        cls, data: PinterestPage, query: str
    ) -> MediaSearchPage[SearchCursor]:
        """Keep pin identities, thumbnails and the native search bookmark."""
        items: list[MediaHit] = []
        for pin in data.results:
            if pin.id is None or pin.type not in {None, "pin"}:
                continue
            image = cls.image(pin.thumbnail)
            link = cls.link(pin, pin.id, image)
            title = None
            for value in (
                pin.title,
                pin.grid_title,
                pin.description,
                pin.seo_alt_text,
            ):
                if value and (label := value.strip()):
                    title = label
                    break
            if link is None or title is None:
                continue
            preview = MediaSourceMapper.artwork(pin.preview, ("i.pinimg.com",))
            creator = pin.creator.strip() if pin.creator else ""
            items.append(
                MediaHit(
                    pin.id,
                    title,
                    link,
                    thumbnail_url=preview or image,
                    creator=creator or None,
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
