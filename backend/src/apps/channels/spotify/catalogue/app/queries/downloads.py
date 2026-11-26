from collections.abc import AsyncIterator

from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.app.interfaces.queries import (
    ISpotifyCatalogue,
)
from src.apps.channels.spotify.catalogue.domain.results.recordings import (
    CollectionRecording,
    UnavailableRecording,
)
from src.apps.channels.spotify.tracks.app.interfaces.matching import (
    ISpotifyMatching,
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
    ) -> AsyncIterator[CollectionRecording]:
        """Select full recordings on demand in playlist order.

        Args:
            playlist_id: Playlist's public Spotify identity.
            token: Optional Spotify catalogue credential.
            youtube_session: Optional scoped session for YouTube recordings.
        Returns:
            One recording or an explicit unavailable item per playlist entry.
        Raises:
            MediaSourceError: The source catalogue is empty or incomplete.
        """
        return self._recordings(
            self.catalogue.playlist(playlist_id, token), youtube_session
        )

    def album(
        self,
        album_id: str,
        *,
        token: SecretStr | None = None,
        youtube_session: SecretStr | None = None,
    ) -> AsyncIterator[CollectionRecording]:
        """Select full recordings on demand in album order.

        Args:
            album_id: Album's public Spotify identity.
            token: Optional Spotify catalogue credential.
            youtube_session: Optional scoped session for YouTube recordings.
        Returns:
            One recording or an explicit unavailable item per album entry.
        Raises:
            MediaSourceError: The source catalogue is empty or incomplete.
        """
        return self._recordings(
            self.catalogue.album(album_id, token), youtube_session
        )

    async def _recordings(
        self, items: AsyncIterator[SpotifyTrack], session: SecretStr | None
    ) -> AsyncIterator[CollectionRecording]:
        has_tracks = False
        async for track in items:
            has_tracks = True
            result: CollectionRecording
            try:
                result = await self.matching.match(
                    track, youtube_session=session
                )
            except MediaSourceError as error:
                result = UnavailableRecording(track, str(error))
            yield result
        if not has_tracks:
            raise MediaSourceError("empty_spotify_collection")
