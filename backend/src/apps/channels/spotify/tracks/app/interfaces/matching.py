from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.spotify.tracks.domain.models.matches import SpotifyMatch
from src.apps.channels.spotify.tracks.domain.models.tracks import SpotifyTrack


class ISpotifyMatching(Protocol):
    async def match(
        self, track: SpotifyTrack, *, youtube_session: SecretStr | None = None
    ) -> SpotifyMatch:
        """Resolve a full recording for one Spotify track."""
        ...
