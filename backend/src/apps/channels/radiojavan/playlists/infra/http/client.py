from pydantic import SecretStr, TypeAdapter, ValidationError

from src.apps.channels.radiojavan.playlists.domain.members import (
    RadioJavanPlaylistType,
)
from src.apps.channels.radiojavan.playlists.infra.http.mappers import playlist
from src.apps.channels.radiojavan.playlists.infra.http.schemas import (
    PublicPlaylist,
    RadioPlaylist,
)
from src.shared.enums.media import MediaKind
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.radiojavan.requests import (
    catalogue_request,
    public_catalogue_url,
)
from src.shared.infra.radiojavan.schemas import RadioMedia
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class RadioJavanPlaylistCatalogue:
    _public = TypeAdapter(tuple[RadioMedia, ...] | PublicPlaylist)

    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def playlist(
        self,
        identity: str,
        api_key: SecretStr | None = None,
        *,
        kind: RadioJavanPlaylistType,
    ) -> MediaCollection:
        try:
            if api_key is None:
                operation = (
                    "video_playlist_with_items"
                    if kind == "video"
                    else "mp3_playlist"
                )
                body = await self.http.read(
                    public_catalogue_url(operation, identity)
                )
                data = self._public.validate_json(body)
                if isinstance(data, tuple):
                    record = RadioPlaylist(
                        id=identity, items=data, total=len(data), next=None
                    )
                else:
                    if data.id is not None and str(data.id) != identity:
                        raise MediaSourceError("invalid_radiojavan_playlist")
                    record = RadioPlaylist(
                        id=identity,
                        items=data.items,
                        total=data.total,
                        count=data.count,
                        next=data.next,
                    )
            else:
                url, headers = catalogue_request(
                    f"{kind}_playlist_with_items", identity, api_key
                )
                record = RadioPlaylist.model_validate(
                    await self.http.object(url, headers=headers)
                )
        except ValidationError:
            raise MediaSourceError("invalid_radiojavan_playlist") from None
        media_kind = MediaKind.VIDEO if kind == "video" else MediaKind.AUDIO
        return playlist(record, media_kind)
