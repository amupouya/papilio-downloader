from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class SearchCursor:
    token: str = field(repr=False)
    client_version: str
    visitor_data: str | None = field(repr=False)


@dataclass(frozen=True, slots=True)
class SearchItem:
    video_id: str
    title: str
    thumbnail_url: str | None
    duration_seconds: int | None
    is_short: bool = False


@dataclass(frozen=True, slots=True)
class SearchPage:
    items: tuple[SearchItem, ...]
    next_cursor: SearchCursor | None
