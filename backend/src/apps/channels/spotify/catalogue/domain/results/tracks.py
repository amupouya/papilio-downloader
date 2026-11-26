from dataclasses import dataclass, field

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


@dataclass(frozen=True, slots=True)
class SpotifyPage:
    items: tuple[SpotifyTrack, ...]
    total: int
    next_url: str | None = field(repr=False)
    artwork_url: str | None = None
