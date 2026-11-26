from base64 import b64decode
from re import DOTALL, compile

from src.apps.channels.spotify.catalogue.app.interfaces.gateway import (
    CollectionKind,
)
from src.apps.channels.spotify.catalogue.domain.identities import (
    check_spotify_id,
)
from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyPage,
)
from src.apps.channels.spotify.catalogue.infra.http.web_schemas import (
    EmbedPage,
    WebCollection,
    WebState,
    WebTrack,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.shared.infra.spotify.mappers import cover
from src.shared.media.errors import MediaSourceError


class SpotifyWeb:
    _state = compile(
        rb'<script\b[^>]*\bid=["\']initialState["\'][^>]*>\s*([A-Za-z0-9+/=]+)\s*</script>'
    )
    _embed = compile(
        rb'<script\b[^>]*\bid=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        DOTALL,
    )

    @classmethod
    def page(
        cls, body: bytes, kind: CollectionKind, media_id: str
    ) -> SpotifyPage:
        """Read the ordered catalogue declared in a public collection page."""
        node = cls._state.search(body)
        if node is None:
            raise MediaSourceError("invalid_spotify_catalogue")
        uri = f"spotify:{kind}:{media_id}"
        try:
            state = WebState.model_validate_json(
                b64decode(node[1], validate=True)
            )
            source = WebCollection.model_validate(state.entities.get(uri))
        except ValueError:
            raise MediaSourceError("invalid_spotify_catalogue") from None
        if source.uri != uri:
            raise MediaSourceError("invalid_spotify_identity")
        if len(source.page.items) > source.page.total:
            raise MediaSourceError("incomplete_spotify_collection")
        items = tuple(cls._track(item.track) for item in source.page.items)
        return SpotifyPage(
            items, source.page.total, None, cover(source.images)
        )

    @classmethod
    def complete_playlist(
        cls, body: bytes, media_id: str, prefix: SpotifyPage
    ) -> SpotifyPage:
        """Accept an embed only if it proves the published count and order."""
        block = cls._embed.search(body)
        try:
            if block is None:
                raise ValueError
            listing = EmbedPage.model_validate_json(block[1]).entity
            if (
                listing.uri != f"spotify:playlist:{media_id}"
                or len(listing.tracks) != prefix.total
            ):
                raise ValueError
            if any(
                row.uri != f"spotify:track:{track.id}"
                for row, track in zip(listing.tracks, prefix.items)
            ):
                raise ValueError
            tail = tuple(
                SpotifyTrack(
                    cls._identity(row.uri),
                    row.title,
                    (row.subtitle,),
                    row.duration / 1000,
                )
                for row in listing.tracks[len(prefix.items) :]
            )
        except ValueError:
            raise MediaSourceError("incomplete_spotify_collection") from None
        return SpotifyPage(
            prefix.items + tail, prefix.total, None, prefix.artwork_url
        )

    @staticmethod
    def _track(track: WebTrack) -> SpotifyTrack:
        return SpotifyTrack(
            SpotifyWeb._identity(track.uri),
            track.name,
            tuple(artist.profile.name for artist in track.artists),
            track.duration_ms / 1000,
            cover(track.images),
            album=track.album,
            disc_number=track.disc_number,
            track_number=track.track_number,
        )

    @staticmethod
    def _identity(uri: str) -> str:
        prefix = "spotify:track:"
        if not uri.startswith(prefix):
            raise MediaSourceError("unsupported_spotify_collection_item")
        identity = uri[len(prefix) :]
        check_spotify_id(identity)
        return identity
