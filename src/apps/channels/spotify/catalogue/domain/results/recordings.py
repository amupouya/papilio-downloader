from dataclasses import dataclass, field
from typing import Literal

from src.apps.channels.spotify.tracks.domain.results.matches import (
    SpotifyMatch,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


@dataclass(frozen=True, slots=True)
class UnavailableRecording:
    track: SpotifyTrack
    reason: str
    kind: Literal["unavailable"] = field(init=False, default="unavailable")


type CollectionRecording = SpotifyMatch | UnavailableRecording
