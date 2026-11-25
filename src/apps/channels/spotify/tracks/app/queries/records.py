from src.apps.channels.spotify.catalogue.app.interfaces.gateway import (
    ISpotifyGateway,
)
from src.apps.channels.spotify.catalogue.domain.identities import (
    check_spotify_id,
)
from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyTrack,
)


class SpotifyTracks:
    def __init__(self, gateway: ISpotifyGateway) -> None:
        self.gateway = gateway

    async def track(self, track_id: str) -> SpotifyTrack:
        """Read a public track and its original artwork."""
        check_spotify_id(track_id)
        track = await self.gateway.track(track_id)
        return track
