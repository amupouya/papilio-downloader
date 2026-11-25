from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class SpotifyTrack:
    id: str
    title: str
    artists: tuple[str, ...]
    duration_seconds: float
    artwork_url: str | None = None


@dataclass(frozen=True, slots=True)
class SpotifyPage:
    items: tuple[SpotifyTrack, ...]
    total: int
    next_url: str | None = field(repr=False)
    artwork_url: str | None = None
