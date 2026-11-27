from dataclasses import replace

from pydantic import SecretStr
from yarl import URL

from src.apps.channels.spotify.catalogue.app.interfaces.gateway import (
    CollectionKind,
)
from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyPage,
)
from src.apps.channels.spotify.catalogue.infra.http.mappers import (
    SpotifyMapper,
)
from src.apps.channels.spotify.catalogue.infra.http.schemas import (
    AlbumEnvelope,
    PageEnvelope,
)
from src.apps.channels.spotify.catalogue.infra.http.web import SpotifyWeb
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.spotify.mappers import cover
from src.shared.media.errors import MediaSourceError

_API = URL("https://api.spotify.com/v1")


class SpotifyGateway:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def page(
        self,
        kind: CollectionKind,
        media_id: str,
        token: SecretStr | None,
        next_url: str | None,
    ) -> SpotifyPage:
        """Read one public or authenticated Spotify catalogue page.

        Args:
            kind: Album or playlist resource.
            media_id: Exact Spotify catalogue ID.
            token: Optional Spotify API credential.
            next_url: Spotify API cursor, if reading a later page.
        Returns:
            Catalogue page with its source order and pagination metadata.
        Raises:
            MediaSourceError: Invalid credential, cursor or provider data.
        """
        if token is None:
            if next_url is not None:
                raise MediaSourceError("unsafe_spotify_cursor")
            result = await self._public_page(kind, media_id)
        else:
            result = await self._api_page(kind, media_id, token, next_url)
        return result

    async def _public_page(
        self, kind: CollectionKind, media_id: str
    ) -> SpotifyPage:
        body = await self.http.read(
            f"https://open.spotify.com/{kind}/{media_id}"
        )
        page = SpotifyWeb.page(body, kind, media_id)
        if kind == "playlist" and len(page.items) < page.total:
            embed = await self.http.read(
                f"https://open.spotify.com/embed/playlist/{media_id}"
            )
            page = SpotifyWeb.complete_playlist(embed, media_id, page)
        return page

    async def _api_page(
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
            result = await self._album(media_id, headers)
        else:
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
                result = SpotifyMapper.page(
                    PageEnvelope.model_validate(data),
                    playlist=kind == "playlist",
                )
            except ValueError:
                raise MediaSourceError(
                    "incomplete_spotify_collection"
                ) from None
        return result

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
            return replace(result, artwork_url=cover(album.images))
        except ValueError:
            raise MediaSourceError("incomplete_spotify_collection") from None
