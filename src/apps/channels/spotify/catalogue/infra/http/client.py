import re
from dataclasses import replace

from pydantic import SecretStr
from yarl import URL

from src.apps.channels.spotify.catalogue.app.interfaces.gateway import (
    CollectionKind,
)
from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyPage,
    SpotifyTrack,
)
from src.apps.channels.spotify.catalogue.infra.http.mappers import (
    SpotifyMapper,
)
from src.apps.channels.spotify.catalogue.infra.http.schemas import (
    AlbumEnvelope,
    EmbedDocument,
    PageEnvelope,
)
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError

_DATA = re.compile(
    rb'<script\b[^>]*\bid=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>', re.S
)
_API = URL("https://api.spotify.com/v1")


class SpotifyGateway:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def track(self, track_id: str) -> SpotifyTrack:
        page = await self.http.read(
            f"https://open.spotify.com/embed/track/{track_id}"
        )
        node = _DATA.search(page)
        if node is None:
            raise MediaSourceError("invalid_spotify_catalogue")
        try:
            result = SpotifyMapper.embed(
                EmbedDocument.model_validate_json(node[1]).track
            )
        except ValueError:
            raise MediaSourceError("invalid_spotify_catalogue") from None
        if result.id != track_id:
            raise MediaSourceError("invalid_spotify_identity")
        return result

    async def page(
        self,
        kind: CollectionKind,
        media_id: str,
        token: SecretStr,
        next_url: str | None,
    ) -> SpotifyPage:
        credential = token.get_secret_value()
        if not credential or any(
            not 33 <= ord(char) <= 126 for char in credential
        ):
            raise MediaSourceError("spotify_access_token_required")
        headers = {"Authorization": "Bearer " + credential}
        if kind == "album" and next_url is None:
            return await self._album(media_id, headers)
        endpoint = _API / (
            f"albums/{media_id}/tracks"
            if kind == "album"
            else f"playlists/{media_id}/items"
        )
        try:
            url = (
                URL(next_url)
                if next_url is not None
                else endpoint.with_query(limit=50)
            )
            if (
                url.origin() != endpoint.origin()
                or url.path != endpoint.path
                or url.raw_user is not None
                or url.raw_password is not None
            ):
                raise ValueError
        except ValueError:
            raise MediaSourceError("unsafe_spotify_cursor") from None
        data = await self.http.object(str(url), headers=headers)
        try:
            return SpotifyMapper.page(
                PageEnvelope.model_validate(data), playlist=kind == "playlist"
            )
        except ValueError:
            raise MediaSourceError("incomplete_spotify_collection") from None

    async def _album(
        self, media_id: str, headers: dict[str, str]
    ) -> SpotifyPage:
        data = await self.http.object(
            str(_API / f"albums/{media_id}"), headers=headers
        )
        try:
            album = AlbumEnvelope.model_validate(data)
            if album.id != media_id:
                raise ValueError
            result = SpotifyMapper.page(album.tracks, playlist=False)
            return replace(
                result, artwork_url=SpotifyMapper.cover(album.images)
            )
        except ValueError:
            raise MediaSourceError("incomplete_spotify_collection") from None
