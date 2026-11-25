from collections.abc import AsyncIterator
from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyTrack,
)


class ISpotifyCatalogue(Protocol):
    async def track(self, track_id: str) -> SpotifyTrack: ...

    def album(
        self, album_id: str, token: SecretStr
    ) -> AsyncIterator[SpotifyTrack]: ...

    def playlist(
        self, playlist_id: str, token: SecretStr
    ) -> AsyncIterator[SpotifyTrack]: ...
