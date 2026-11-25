from typing import Protocol

from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyTrack,
)
from src.apps.channels.spotify.matching.domain.results.matches import (
    SpotifyMatch,
)


class ISpotifyMatching(Protocol):
    async def match(self, track: SpotifyTrack) -> SpotifyMatch:
        """Resolve a full recording for one Spotify track."""
        ...
