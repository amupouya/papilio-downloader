from dataclasses import dataclass, field

from src.shared.media.results import MediaAsset, MediaBody


@dataclass(frozen=True, slots=True)
class BorrowedFile:
    filename: str
    mime_type: str
    body: MediaBody = field(repr=False)


@dataclass(frozen=True, slots=True)
class UnavailableAsset:
    reason: str


@dataclass(frozen=True, slots=True)
class RedirectDownload:
    url: str = field(repr=False)


type DownloadMember = MediaAsset | BorrowedFile | UnavailableAsset
type SourceSelection = DownloadMember | RedirectDownload
