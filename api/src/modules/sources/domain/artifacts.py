from dataclasses import dataclass, field

from pydantic import SecretBytes

from downloader_contracts.media import MediaMetadata


@dataclass(frozen=True)
class SourceMember:
    archive_name: str
    filename: str
    bytes: int
    source_url: str | None = None
    media: MediaMetadata | None = None


@dataclass(frozen=True)
class SourceFile:
    bytes: int
    filename: str
    source_url: str | None = None
    renewed_cookies: SecretBytes | None = field(
        default=None, repr=False, compare=False
    )
    members: tuple[SourceMember, ...] = ()
    media: MediaMetadata | None = None
    public: bool = False
