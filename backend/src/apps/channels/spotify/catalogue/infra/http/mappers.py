from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyPage,
)
from src.apps.channels.spotify.catalogue.infra.http.schemas import (
    APITrack,
    PageEnvelope,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import (
    SpotifyTrack,
)
from src.shared.infra.spotify.mappers import cover


class SpotifyMapper:
    @staticmethod
    def page(envelope: PageEnvelope, *, playlist: bool) -> SpotifyPage:
        items = []
        for source in envelope.items:
            raw = (
                source.get("item", source.get("track")) if playlist else source
            )
            track = APITrack.model_validate(raw)
            items.append(
                SpotifyTrack(
                    track.id,
                    track.name,
                    tuple(entry.name for entry in track.artists),
                    track.duration_ms / 1000,
                    cover(track.images),
                    album=track.album,
                    disc_number=track.disc_number,
                    track_number=track.track_number,
                )
            )
        return SpotifyPage(tuple(items), envelope.total, envelope.next)
