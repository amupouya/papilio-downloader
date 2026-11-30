from dataclasses import dataclass, field
from typing import Literal

from src.shared.media.results import MediaAsset


@dataclass(frozen=True, slots=True)
class SoundCloudMember:
    id: str
    url: str = field(repr=False)
    restricted: bool = False


@dataclass(frozen=True, slots=True)
class SoundCloudSet:
    title: str
    members: tuple[SoundCloudMember, ...]


@dataclass(frozen=True, slots=True)
class SoundCloudUnavailable:
    reason: str
    kind: Literal["unavailable"] = "unavailable"


type SoundCloudRecording = MediaAsset | SoundCloudUnavailable
