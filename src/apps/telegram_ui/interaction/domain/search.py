from dataclasses import dataclass
from enum import StrEnum


class SearchSource(StrEnum):
    YOUTUBE = "youtube"
    SOUNDCLOUD = "soundcloud"
    PINTEREST = "pinterest"


class SearchUnavailable(Exception):
    """The selected catalogue cannot answer this search."""


@dataclass(frozen=True, slots=True)
class SearchResult:
    title: str
    url: str
    artist: str | None = None
    duration_seconds: float | None = None
