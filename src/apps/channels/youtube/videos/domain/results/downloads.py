from collections.abc import AsyncIterator
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class VideoDetails:
    id: str
    title: str
    height: int
    duration_seconds: float


@dataclass(frozen=True, slots=True)
class VideoSource:
    video: VideoDetails
    url: str = field(repr=False)
    size_bytes: int | None
    user_agent: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class VideoDownload:
    video: VideoDetails
    size_bytes: int | None
    chunks: AsyncIterator[bytes] = field(repr=False)
