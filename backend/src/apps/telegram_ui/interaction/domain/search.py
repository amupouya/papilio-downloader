from dataclasses import dataclass
from enum import StrEnum


class SearchSource(StrEnum):
    YOUTUBE = "youtube"
    SOUNDCLOUD = "soundcloud"
    PINTEREST = "pinterest"


class SearchFailure(StrEnum):
    DISABLED = "search_disabled"
    UNAVAILABLE = "search_provider_unavailable"


@dataclass(frozen=True, slots=True)
class SearchResult:
    title: str
    url: str
    artist: str | None = None
    duration_seconds: float | None = None
    thumbnail_url: str | None = None
    creator: str | None = None
