from typing import Protocol

from downloader_contracts.music import MusicResults, MusicTrack


class MusicCatalogue(Protocol):
    async def search(self, query: str) -> list[MusicTrack]: ...


class IMusicSearch(Protocol):
    async def search(self, query: str) -> MusicResults: ...
