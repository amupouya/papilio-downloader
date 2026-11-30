import re
from collections.abc import Iterator
from urllib.parse import urlsplit

from pydantic import ValidationError

from src.apps.channels.youtube.search.domain.results.pages import (
    SearchItem,
    SourcePage,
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
    def first(cls, page: FirstPage, config: WebConfiguration) -> SourcePage:
        """Map the public first page and preserve its continuation context."""
        return cls._page(
            page.entries,
            config.version,
            page.visitor_data or config.visitor_data,
        )

    @classmethod
    def continuation(cls, page: ContinuationPage) -> SourcePage | None:
        """Map a continuation response without repeating the initial query."""
        batches = [
            action.entries
            for action in page.actions
            if action.entries is not None
        ]
        entries = (
            tuple(entry for batch in batches for entry in batch)
            if batches
            else page.entries
        )
        result = (
            cls._page(entries, None, page.visitor_data)
            if entries is not None
            else None
        )
        return result

    @classmethod
    def _page(
        cls,
        entries: tuple[ResultEntry, ...],
        version: str | None,
        visitor_data: str | None,
    ) -> SourcePage:
        token = None
        for entry in reversed(entries):
            if entry.continuation:
                token = entry.continuation
                break
        return SourcePage(
            items=tuple(cls._items(entries)),
            continuation=token,
            client_version=version,
            visitor_data=visitor_data,
        )

    @classmethod
    def _items(cls, entries: tuple[ResultEntry, ...]) -> Iterator[SearchItem]:
        for entry in entries:
            try:
                if entry.video is not None:
                    video = VideoRenderer.model_validate(entry.video)
                    title = cls._text(video.title)
                    if title:
                        channel = (
                            cls._text(video.channel) if video.channel else ""
                        )
                        yield SearchItem(
                            video_id=video.video_id,
                            title=title,
                            thumbnail_url=cls._thumbnail(video.thumbnails),
                            duration_seconds=cls._duration(video.duration),
                            is_short=video.reel_id == video.video_id,
                            channel=channel or None,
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
            result = None
        else:
            seconds = 0
            for part in text.split(":"):
                seconds = seconds * 60 + int(part)
            result = seconds
        return result

    @staticmethod
    def _thumbnail(thumbnails: tuple[Thumbnail, ...]) -> str | None:
        selected = None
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
                    selected = url
                    break
            except ValueError:
                continue
        return selected
