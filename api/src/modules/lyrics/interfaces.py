from typing import Protocol

from downloader_contracts.music import LyricsQuery, LyricsView


class ILyrics(Protocol):
    async def get(self, query: LyricsQuery) -> LyricsView: ...


class LyricsCatalogue(Protocol):
    async def get(self, query: LyricsQuery) -> LyricsView: ...
