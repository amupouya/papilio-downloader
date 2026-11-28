from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.media.metadata import MediaMetadata


@dataclass(frozen=True, slots=True)
class MediaAsset:
    url: str = field(repr=False)
    kind: MediaKind
    extension: str
    title: str | None = None
    size_bytes: int | None = None
    duration_seconds: float | None = None
    manifest: ManifestFormat | None = None
    user_agent: str | None = field(default=None, repr=False)
    artist: str | None = None
    artwork_url: str | None = field(default=None, repr=False)
    metadata: MediaMetadata = field(default_factory=MediaMetadata)
    request_headers: tuple[tuple[str, str], ...] = field(
        default=(), repr=False
    )
    audio_track: "MediaAsset | None" = field(default=None, repr=False)
    native_resolutions: tuple[int, ...] = ()
    has_audio: bool | None = None


@dataclass(frozen=True, slots=True)
class MediaCollection:
    items: tuple[MediaAsset, ...]


@dataclass(frozen=True, slots=True)
class MediaBody:
    size_bytes: int | None
    chunks: AsyncIterator[bytes] = field(repr=False)
    resolution: int | None = None
    media_type: str | None = None
