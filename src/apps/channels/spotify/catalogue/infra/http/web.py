from base64 import b64decode
from re import compile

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
        if len(source.page.items) != source.page.total:
            raise MediaSourceError("incomplete_spotify_collection")
        items = tuple(cls._track(item.track) for item in source.page.items)
        return SpotifyPage(
            items, source.page.total, None, cover(source.images)
        )

    @staticmethod
    def _track(track: WebTrack) -> SpotifyTrack:
        prefix = "spotify:track:"
        if not track.uri.startswith(prefix):
            raise MediaSourceError("unsupported_spotify_collection_item")
        identity = track.uri[len(prefix) :]
        check_spotify_id(identity)
        return SpotifyTrack(
            identity,
            track.name,
            tuple(artist.profile.name for artist in track.artists),
            track.duration_ms / 1000,
            cover(track.images),
        )
