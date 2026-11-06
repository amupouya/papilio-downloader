import asyncio
from collections.abc import Awaitable, Callable
from typing import Literal, Protocol

from pydantic import SecretBytes

from downloader_contracts.api import TransferProgress
from downloader_contracts.engine import ExtractionRequest
from downloader_contracts.media import MediaMetadata
from downloader_contracts.music import MusicTrack
from downloader_contracts.quality import DownloadProfile
from downloader_contracts.search import SourceSearchPage, SourceSearchRequest
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.artifacts import SourceMember as SourceMember
from src.modules.sources.domain.catalogue import (
    Candidate,
    Track,
    TrackCollection,
)

Progress = Callable[[TransferProgress], Awaitable[bool]]


class IHeavySourceWork(Protocol):
    @property
    def heavy_slots(self) -> asyncio.Semaphore: ...


class ISourceMetadata(Protocol):
    async def describe(self, url: str) -> MediaMetadata | None: ...


class ISourceCatalogue(Protocol):
    async def collection(self, url: str) -> "TrackCollection": ...


class IMusicSources(Protocol):
    async def search_music(self, query: str) -> list[MusicTrack]: ...


class ISourceTransfers(Protocol):
    def source(self, url: str) -> str: ...
    def validate(self, url: str) -> str: ...

    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Progress,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile: ...


class DirectFileEngine(Protocol):
    async def download(
        self, id: str, token: str, url: str, progress: Progress
    ) -> SourceFile: ...


class ExtractorEngine(Protocol):
    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Progress,
        cookies: SecretBytes | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile: ...


class RemoteExtractorEngine(ExtractorEngine, Protocol):
    pass


class UnknownExtractorEngine(ExtractorEngine, Protocol):
    pass


class IEdgeExtraction(Protocol):
    def ready(self) -> bool: ...

    async def execute(
        self, request: ExtractionRequest, progress: Progress
    ) -> SourceFile: ...


class IExtractionRoute(Protocol):
    def ready(self) -> bool: ...


class MediaNormalizer(Protocol):
    async def normalize(
        self,
        id: str,
        token: str,
        file: SourceFile,
        progress: Progress,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile: ...


class TrackCatalogue(Protocol):
    def collection(self, url: str) -> TrackCollection: ...
    def track(self, url: str) -> Track: ...
    def search(
        self, track: Track, source: Literal["youtube", "soundcloud"]
    ) -> list[Candidate]: ...


class IPlatformSearch(Protocol):
    async def page(
        self, request: "SourceSearchRequest"
    ) -> "SourceSearchPage": ...
