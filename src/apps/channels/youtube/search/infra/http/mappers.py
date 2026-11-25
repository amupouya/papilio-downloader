import re
from collections.abc import Iterator
from urllib.parse import urlsplit

from pydantic import ValidationError

from src.apps.channels.youtube.search.domain.errors import YouTubeSearchError
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SearchItem,
    SearchPage,
)
from src.apps.channels.youtube.search.infra.http.schemas import (
    ContinuationPage,
    FirstPage,
    ResultEntry,
    ShortsRenderer,
    Thumbnail,
    VideoRenderer,
    VideoText,
    WebConfiguration,
)

_DURATION = re.compile(r"[0-9]{1,4}(?::[0-5][0-9]){1,2}")


class SearchPageMapper:
    @classmethod
    def first(cls, page: FirstPage, config: WebConfiguration) -> SearchPage:
        """Map the public first page and preserve its continuation context."""
        return cls._page(
            page.entries,
            config.version,
            page.visitor_data or config.visitor_data,
        )

    @classmethod
    def next(cls, page: ContinuationPage, cursor: SearchCursor) -> SearchPage:
        """Map a continuation response without repeating the initial query."""
        batches = [
            action.entries
            for action in page.actions
            if action.entries is not None
        ]
        if batches:
            entries = tuple(entry for batch in batches for entry in batch)
        elif page.entries is not None:
            entries = page.entries
        else:
            raise YouTubeSearchError("invalid_search_response")
        result = cls._page(
            entries,
            cursor.client_version,
            page.visitor_data or cursor.visitor_data,
        )
        if (
            result.next_cursor is not None
            and result.next_cursor.token == cursor.token
        ):
            raise YouTubeSearchError("repeated_search_cursor")
        return result

    @classmethod
    def _page(
        cls,
        entries: tuple[ResultEntry, ...],
        version: str | None,
        visitor_data: str | None,
    ) -> SearchPage:
        token = next(
            (
                entry.continuation
                for entry in reversed(entries)
                if entry.continuation
            ),
            None,
        )
        cursor = None
        if token is not None:
            if version is None:
                raise YouTubeSearchError("invalid_search_response")
            cursor = SearchCursor(
                token=token, client_version=version, visitor_data=visitor_data
            )
        return SearchPage(tuple(cls._items(entries)), cursor)

    @classmethod
    def _items(cls, entries: tuple[ResultEntry, ...]) -> Iterator[SearchItem]:
        for entry in entries:
            try:
                if entry.video is not None:
                    video = VideoRenderer.model_validate(entry.video)
                    title = cls._text(video.title)
                    if title:
                        yield SearchItem(
                            video_id=video.video_id,
                            title=title,
                            thumbnail_url=cls._thumbnail(video.thumbnails),
                            duration_seconds=cls._duration(video.duration),
                            is_short=video.reel_id == video.video_id,
                        )
                if entry.short is not None:
                    short = ShortsRenderer.model_validate(entry.short)
                    if title := short.title.strip():
                        yield SearchItem(
                            video_id=short.video_id,
                            title=title,
                            thumbnail_url=cls._thumbnail(short.thumbnails),
                            duration_seconds=None,
                            is_short=True,
                        )
            except ValidationError:
                # An incomplete card does not invalidate the provider page.
                pass
            yield from cls._items(entry.children)

    @staticmethod
    def _text(value: VideoText) -> str:
        return (
            value.simple or "".join(run.text for run in value.runs)
        ).strip()

    @classmethod
    def _duration(cls, value: VideoText | None) -> int | None:
        text = cls._text(value) if value else ""
        if _DURATION.fullmatch(text) is None:
            return None
        seconds = 0
        for part in text.split(":"):
            seconds = seconds * 60 + int(part)
        return seconds

    @staticmethod
    def _thumbnail(thumbnails: tuple[Thumbnail, ...]) -> str | None:
        for thumbnail in sorted(
            thumbnails, key=lambda item: item.width, reverse=True
        ):
            url = (
                "https:" + thumbnail.url
                if thumbnail.url.startswith("//")
                else thumbnail.url
            )
            try:
                target = urlsplit(url)
                host = target.hostname or ""
                if (
                    target.scheme == "https"
                    and target.port in {None, 443}
                    and target.username is None
                    and target.password is None
                    and (
                        host.endswith(".ytimg.com")
                        or host == "img.youtube.com"
                    )
                ):
                    return url
            except ValueError:
                continue
        return None
