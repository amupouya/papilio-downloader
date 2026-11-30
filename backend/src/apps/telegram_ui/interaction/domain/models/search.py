from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SearchResult:
    title: str
    url: str
    artist: str | None = None
    duration_seconds: float | None = None
    thumbnail_url: str | None = None
    creator: str | None = None
