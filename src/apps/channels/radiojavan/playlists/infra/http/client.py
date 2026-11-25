from pydantic import SecretStr, ValidationError

from src.apps.channels.radiojavan.playlists.app.interfaces.catalogues import (
    RadioJavanPlaylistType,
)
from src.apps.channels.radiojavan.playlists.infra.http.mappers import playlist
from src.apps.channels.radiojavan.playlists.infra.http.schemas import (
    RadioPlaylist,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.radiojavan.requests import catalogue_request
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class RadioJavanPlaylistCatalogue:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def playlist(
        self,
        identity: str,
        api_key: SecretStr,
        *,
        kind: RadioJavanPlaylistType,
    ) -> MediaCollection:
        url, headers = catalogue_request(
            f"{kind}_playlist_with_items", identity, api_key
        )
        try:
            record = RadioPlaylist.model_validate(
                await self.http.object(url, headers=headers)
            )
        except ValidationError:
            raise MediaSourceError("invalid_radiojavan_playlist") from None
        media_kind = MediaKind.VIDEO if kind == "video" else MediaKind.AUDIO
        return playlist(record, media_kind)
