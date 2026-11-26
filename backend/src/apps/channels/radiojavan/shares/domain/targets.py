from dataclasses import dataclass
from typing import Literal

TargetKind = Literal["song", "video", "podcast", "playlist", "video_playlist"]
ShareKind = Literal["m", "v", "p"]


@dataclass(frozen=True, slots=True)
class ShareTarget:
    kind: TargetKind
    identity: str
