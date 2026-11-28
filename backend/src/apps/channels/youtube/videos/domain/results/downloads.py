from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from src.shared.media.metadata import MediaMetadata
from src.shared.media.results import MediaAsset


@dataclass(frozen=True, slots=True)
class VideoDetails:
    id: str
    title: str
    height: int
    duration_seconds: float
    metadata: MediaMetadata = field(default_factory=MediaMetadata)
    artwork_url: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class VideoSource:
    video: VideoDetails
    url: str = field(repr=False)
    size_bytes: int | None
    user_agent: str | None = field(default=None, repr=False)
    audio: MediaAsset | None = field(default=None, repr=False)
    native_resolutions: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class VideoDownload:
    video: VideoDetails
    size_bytes: int | None
    chunks: AsyncIterator[bytes] = field(repr=False)
