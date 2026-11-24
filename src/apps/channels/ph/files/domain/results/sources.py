from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from src.shared.enums.manifests import ManifestFormat


@dataclass(frozen=True, slots=True)
class RemoteFile:
    filename: str
    media_type: str
    size_bytes: int | None
    chunks: AsyncIterator[bytes] = field(repr=False)


@dataclass(frozen=True, slots=True)
class PageSource:
    url: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class ManifestSource:
    url: str = field(repr=False)
    format: ManifestFormat


@dataclass(frozen=True, slots=True)
class SourceRedirect:
    url: str = field(repr=False)


type FileSource = RemoteFile | PageSource | ManifestSource | SourceRedirect
