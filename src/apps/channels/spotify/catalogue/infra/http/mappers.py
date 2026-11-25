from urllib.parse import urlsplit

from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyPage,
    SpotifyTrack,
)
from src.apps.channels.spotify.catalogue.infra.http.schemas import (
    APITrack,
    Artwork,
    EmbedTrack,
    PageEnvelope,
)


class SpotifyMapper:
    @classmethod
    def embed(cls, track: EmbedTrack) -> SpotifyTrack:
        return SpotifyTrack(
            track.id,
            track.title,
            tuple(entry.name for entry in track.artists),
            track.duration / 1000,
            cls.cover(track.images),
        )

    @classmethod
    def page(cls, envelope: PageEnvelope, *, playlist: bool) -> SpotifyPage:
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
                    cls.cover(track.images),
                )
            )
        return SpotifyPage(tuple(items), envelope.total, envelope.next)

    @staticmethod
    def cover(images: tuple[Artwork, ...]) -> str | None:
        for item in sorted(
            images, key=lambda row: row.width or 0, reverse=True
        ):
            target = urlsplit(item.url)
            if (
                target.scheme == "https"
                and target.hostname
                in {
                    "i.scdn.co",
                    "image-cdn-ak.spotifycdn.com",
                    "image-cdn-fa.spotifycdn.com",
                }
                and target.port in {None, 443}
                and target.username is None
            ):
                return item.url
        return None
