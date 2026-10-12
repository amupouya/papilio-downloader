from dataclasses import dataclass
from typing import Literal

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
    fallback_source: Literal["youtube", "soundcloud"] | None = None


class SpotifyResolution:
    def __init__(
        self,
        catalogue: TrackCatalogue,
        primary: Literal["youtube", "soundcloud"] = "youtube",
        allow_fallback: bool = True,
    ):
        self.catalogue = catalogue
        self.allow_fallback = allow_fallback
        self.primary: Literal["youtube", "soundcloud"] = primary
        self.secondary: Literal["youtube", "soundcloud"] = (
            "soundcloud" if primary == "youtube" else "youtube"
        )

    def resolve(self, url: str) -> TrackResolution:
        return self.resolve_track(self.catalogue.track(url))

    def resolve_track(self, track: Track) -> TrackResolution:
        candidates = matching_tracks(
            track, self.catalogue.search(track, self.primary)
        )
        fallback = self.secondary if self.allow_fallback else None
        if not candidates and self.allow_fallback:
            candidates = list(self.alternatives(track))
            fallback = None
        if not candidates:
            raise ValueError("matching_track_unavailable")
        return TrackResolution(track, tuple(candidates[:6]), fallback)

    def alternatives(
        self,
        track: Track,
        source: Literal["youtube", "soundcloud"] | None = None,
    ) -> tuple[Candidate, ...]:
        candidates = matching_tracks(
            track, self.catalogue.search(track, source or self.secondary)
        )
        return tuple(candidates[:6])
