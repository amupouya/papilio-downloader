from typing import Protocol

from src.apps.channels.spotify.tracks.domain.results.matches import (
    SpotifyMatch,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


class ISpotifyMatching(Protocol):
    async def match(self, track: SpotifyTrack) -> SpotifyMatch:
        """Resolve a full recording for one Spotify track."""
        ...
