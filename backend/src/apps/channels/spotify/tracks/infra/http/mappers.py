from src.apps.channels.spotify.tracks.domain.results.tracks import (
    SpotifyTrack,
)
from src.apps.channels.spotify.tracks.infra.http.schemas import EmbedTrack
from src.shared.infra.spotify.mappers import cover


def track_metadata(track: EmbedTrack) -> SpotifyTrack:
    return SpotifyTrack(
        track.id,
        track.title,
        tuple(entry.name for entry in track.artists),
        track.duration / 1000,
        cover(track.images),
        album=track.album,
    )
