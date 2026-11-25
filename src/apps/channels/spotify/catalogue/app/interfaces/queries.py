from collections.abc import AsyncIterator
from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


class ISpotifyCatalogue(Protocol):
    def album(
        self, album_id: str, token: SecretStr | None = None
    ) -> AsyncIterator[SpotifyTrack]: ...

    def playlist(
        self, playlist_id: str, token: SecretStr | None = None
    ) -> AsyncIterator[SpotifyTrack]: ...
