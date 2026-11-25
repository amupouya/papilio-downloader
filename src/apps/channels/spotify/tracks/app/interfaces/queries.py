from typing import Protocol

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


class ISpotifyTracks(Protocol):
    async def track(self, track_id: str) -> SpotifyTrack: ...
