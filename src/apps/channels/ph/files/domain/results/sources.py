from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Literal

from src.shared.enums.manifests import ManifestFormat


@dataclass(frozen=True, slots=True)
class RemoteFile:
    filename: str
    media_type: str
    size_bytes: int | None
    chunks: AsyncIterator[bytes] = field(repr=False)
    kind: Literal["file"] = field(init=False, default="file")


@dataclass(frozen=True, slots=True)
class PageSource:
    url: str = field(repr=False)
    kind: Literal["page"] = field(init=False, default="page")


@dataclass(frozen=True, slots=True)
class ManifestSource:
    url: str = field(repr=False)
    format: ManifestFormat
    kind: Literal["manifest"] = field(init=False, default="manifest")


@dataclass(frozen=True, slots=True)
class SourceRedirect:
    url: str = field(repr=False)
    kind: Literal["redirect"] = field(init=False, default="redirect")


type FileSource = RemoteFile | PageSource | ManifestSource | SourceRedirect
