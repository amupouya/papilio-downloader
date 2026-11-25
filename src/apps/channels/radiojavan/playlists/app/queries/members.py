from pydantic import SecretStr

from src.apps.channels.radiojavan.catalogue.domain.identities import (
    check_identity,
)
from src.apps.channels.radiojavan.playlists.app.interfaces.catalogues import (
    IRadioJavanPlaylistCatalogue,
)
from src.shared.media.results import MediaCollection


class RadioJavanPlaylists:
    def __init__(self, catalogue: IRadioJavanPlaylistCatalogue) -> None:
        self.catalogue = catalogue

    async def playlist(
        self, playlist_id: str, api_key: SecretStr | None = None
    ) -> MediaCollection:
        """Resolve all songs of the playlist in provider order."""
        check_identity(playlist_id)
        collection = await self.catalogue.playlist(
            playlist_id, api_key, kind="mp3"
        )
        return collection

    async def video_playlist(
        self, playlist_id: str, api_key: SecretStr | None = None
    ) -> MediaCollection:
        """Resolve all videos of the playlist in provider order."""
        check_identity(playlist_id)
        collection = await self.catalogue.playlist(
            playlist_id, api_key, kind="video"
        )
        return collection
