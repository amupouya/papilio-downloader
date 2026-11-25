from dataclasses import dataclass

from src.apps.channels.spotify.tracks.domain.results.matches import (
    SpotifyMatch,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


@dataclass(frozen=True, slots=True)
class UnavailableRecording:
    track: SpotifyTrack
    reason: str


type CollectionRecording = SpotifyMatch | UnavailableRecording
