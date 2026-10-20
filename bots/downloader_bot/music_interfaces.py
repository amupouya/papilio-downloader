from contextlib import AbstractAsyncContextManager
from pathlib import Path
from typing import Protocol

from downloader_contracts.music import (
    LyricsQuery,
    LyricsView,
    MusicResults,
    RecognitionCreate,
    RecognitionNotice,
    RecognitionView,
)


class MusicBackend(Protocol):
    async def music_sources(
        self, owner: int, query: str, key: str, message_id: int
    ) -> RecognitionView: ...
    async def music_search(self, query: str) -> MusicResults: ...
    async def lyrics(self, query: LyricsQuery) -> LyricsView: ...
    async def recognize(
        self, owner: int, body: RecognitionCreate
    ) -> RecognitionView: ...
    async def recognition(self, owner: int, id: str) -> RecognitionView: ...
    async def recognize_job(
        self, owner: int, job: str, key: str, message_id: int
    ) -> RecognitionView: ...
    async def recognize_file(
        self, owner: int, path: Path, key: str, message_id: int
    ) -> RecognitionView: ...


class IMusicCards(Protocol):
    async def show(self, notice: RecognitionNotice) -> bool: ...


class IMusicSamples(Protocol):
    def file(
        self, file_id: str, size: int | None
    ) -> AbstractAsyncContextManager[Path]: ...
