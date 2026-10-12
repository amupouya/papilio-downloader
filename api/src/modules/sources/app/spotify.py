from dataclasses import dataclass

from src.modules.sources.domain.catalogue import (
    Candidate,
    Track,
    matching_tracks,
)
from src.modules.sources.interfaces import TrackCatalogue


@dataclass(frozen=True)
class TrackResolution:
    track: Track
    candidates: tuple[Candidate, ...]


class SpotifyResolution:
    def __init__(self, catalogue: TrackCatalogue):
        self.catalogue = catalogue

    def resolve(self, url: str) -> TrackResolution:
        track = self.catalogue.track(url)
        candidates = matching_tracks(
            track, self.catalogue.search(track, "youtube")
        )
        if not candidates:
            candidates = list(self.alternatives(track))
        if not candidates:
            raise ValueError("matching_track_unavailable")
        return TrackResolution(track, tuple(candidates[:2]))

    def alternatives(self, track: Track) -> tuple[Candidate, ...]:
        candidates = matching_tracks(
            track, self.catalogue.search(track, "soundcloud")
        )
        return tuple(candidates[:2])
