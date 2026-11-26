from typing import Protocol

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


class ISpotifyTrackGateway(Protocol):
    async def track(self, track_id: str) -> SpotifyTrack: ...
