from dataclasses import dataclass

from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyTrack,
)
from src.shared.enums.channels import DownloadChannel
from src.shared.media.results import MediaAsset


@dataclass(frozen=True, slots=True)
class SpotifyMatch:
    track: SpotifyTrack
    audio: MediaAsset
    source: DownloadChannel
