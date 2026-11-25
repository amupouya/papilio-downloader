from collections.abc import AsyncIterator

from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.app.interfaces.queries import (
    ISpotifyCatalogue,
)
from src.apps.channels.spotify.tracks.app.interfaces.matching import (
    ISpotifyMatching,
)
from src.apps.channels.spotify.tracks.domain.results.matches import (
    SpotifyMatch,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.shared.media.errors import MediaSourceError


class SpotifyDownloads:
    def __init__(
        self, catalogue: ISpotifyCatalogue, matching: ISpotifyMatching
    ) -> None:
        self.catalogue = catalogue
        self.matching = matching

    def playlist(
        self,
        playlist_id: str,
        *,
        token: SecretStr | None = None,
        youtube_session: SecretStr | None = None,
    ) -> AsyncIterator[SpotifyMatch]:
        """Select full recordings on demand in playlist order."""
        return self._recordings(
            self.catalogue.playlist(playlist_id, token), youtube_session
        )

    def album(
        self,
        album_id: str,
        *,
        token: SecretStr | None = None,
        youtube_session: SecretStr | None = None,
    ) -> AsyncIterator[SpotifyMatch]:
        """Select full recordings on demand in album order."""
        return self._recordings(
            self.catalogue.album(album_id, token), youtube_session
        )

    async def _recordings(
        self, items: AsyncIterator[SpotifyTrack], session: SecretStr | None
    ) -> AsyncIterator[SpotifyMatch]:
        has_tracks = False
        async for track in items:
            has_tracks = True
            yield await self.matching.match(track, youtube_session=session)
        if not has_tracks:
            raise MediaSourceError("empty_spotify_collection")
