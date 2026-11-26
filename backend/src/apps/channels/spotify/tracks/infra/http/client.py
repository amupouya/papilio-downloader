import re

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.apps.channels.spotify.tracks.infra.http.mappers import track_metadata
from src.apps.channels.spotify.tracks.infra.http.schemas import EmbedDocument
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError

_DATA = re.compile(
    rb'<script\b[^>]*\bid=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>', re.S
)


class SpotifyTrackGateway:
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
            result = track_metadata(
                EmbedDocument.model_validate_json(node[1]).track
            )
        except ValueError:
            raise MediaSourceError("invalid_spotify_catalogue") from None
        if result.id != track_id:
            raise MediaSourceError("invalid_spotify_identity")
        return result
