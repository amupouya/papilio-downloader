from collections.abc import AsyncIterator
from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.domain.results.recordings import (
    CollectionRecording,
)


class ISpotifyDownloads(Protocol):
    def playlist(
        self,
        playlist_id: str,
        *,
        token: SecretStr | None = None,
        youtube_session: SecretStr | None = None,
    ) -> AsyncIterator[CollectionRecording]: ...

    def album(
        self,
        album_id: str,
        *,
        token: SecretStr | None = None,
        youtube_session: SecretStr | None = None,
    ) -> AsyncIterator[CollectionRecording]: ...
