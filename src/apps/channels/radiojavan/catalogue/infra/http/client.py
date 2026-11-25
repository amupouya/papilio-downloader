from pydantic import SecretStr, ValidationError

from src.apps.channels.radiojavan.catalogue.app.interfaces.catalogues import (
    RadioJavanPlaylistType,
    RadioJavanType,
)
from src.apps.channels.radiojavan.catalogue.infra.http import mappers
from src.apps.channels.radiojavan.catalogue.infra.http.requests import (
    catalogue_request,
)
from src.apps.channels.radiojavan.catalogue.infra.http.schemas import (
    RadioMedia,
    RadioPlaylist,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.http.links import PublicLinkExpander
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaCollection


class RadioJavanCatalogue:
    def __init__(self, http: CatalogueHTTP, links: PublicLinkExpander) -> None:
        self.http = http
        self.links = links

    async def media(
        self, kind: RadioJavanType, identity: str, api_key: SecretStr
    ) -> MediaAsset:
        url, headers = catalogue_request(kind, identity, api_key)
        try:
            record = RadioMedia.model_validate(
                await self.http.object(url, headers=headers)
            )
        except ValidationError:
            raise MediaSourceError("invalid_radiojavan_media") from None
        media_kind = MediaKind.VIDEO if kind == "video" else MediaKind.AUDIO
        return mappers.media(record, media_kind)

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
        return mappers.playlist(record, media_kind)

    async def expand(self, url: str) -> str:
        return await self.links.expand(
            url,
            aliases=("rj.app", "www.rj.app"),
            destinations=(
                "play.radiojavan.com",
                "www.radiojavan.com",
                "radiojavan.com",
            ),
        )
