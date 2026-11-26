from dataclasses import dataclass, field
from typing import Literal

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.shared.enums.channels import DownloadChannel
from src.shared.media.results import MediaAsset


@dataclass(frozen=True, slots=True)
class SpotifyMatch:
    track: SpotifyTrack
    audio: MediaAsset
    source: DownloadChannel
    kind: Literal["matched"] = field(init=False, default="matched")
