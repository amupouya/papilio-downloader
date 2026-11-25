from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SpotifyTrack:
    id: str
    title: str
    artists: tuple[str, ...]
    duration_seconds: float
    artwork_url: str | None = None
