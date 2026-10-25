"""Confirmed Telegram file identity, independent of source extraction."""

from dataclasses import dataclass, field

from downloader_contracts.media import MediaMetadata


@dataclass(frozen=True, slots=True)
class TelegramArtifact:
    file_id: str = field(repr=False)
    sha256: str
    filename: str
    bytes: int
    item_index: int = -1
    total_items: int = 1
    source_url: str | None = None
    media: MediaMetadata | None = None
