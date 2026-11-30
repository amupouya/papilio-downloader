from dataclasses import dataclass, field
from enum import StrEnum


class SearchFailure(StrEnum):
    INVALID_RESPONSE = "invalid_search_response"
    REPEATED_CURSOR = "repeated_search_cursor"
    UNAVAILABLE = "search_provider_unavailable"
    TIMEOUT = "search_timeout"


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
    channel: str | None = None


@dataclass(frozen=True, slots=True)
class SearchPage:
    items: tuple[SearchItem, ...]
    next_cursor: SearchCursor | None


@dataclass(frozen=True, slots=True)
class SourcePage:
    items: tuple[SearchItem, ...]
    continuation: str | None = field(repr=False)
    client_version: str | None = None
    visitor_data: str | None = field(default=None, repr=False)
