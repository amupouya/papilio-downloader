from dataclasses import dataclass, field
from typing import Literal

from src.shared.media.results import MediaAsset, MediaBody


@dataclass(frozen=True, slots=True)
class SelectedAsset:
    asset: MediaAsset
    kind: Literal["asset"] = field(init=False, default="asset")


@dataclass(frozen=True, slots=True)
class BorrowedFile:
    filename: str
    mime_type: str
    body: MediaBody = field(repr=False)
    kind: Literal["borrowed"] = field(init=False, default="borrowed")


@dataclass(frozen=True, slots=True)
class UnavailableAsset:
    reason: str
    kind: Literal["unavailable"] = field(init=False, default="unavailable")


@dataclass(frozen=True, slots=True)
class RedirectDownload:
    url: str = field(repr=False)
    kind: Literal["redirect"] = field(init=False, default="redirect")


type DownloadFile = SelectedAsset | BorrowedFile
type DownloadMember = DownloadFile | UnavailableAsset
type SourceSelection = DownloadMember | RedirectDownload
