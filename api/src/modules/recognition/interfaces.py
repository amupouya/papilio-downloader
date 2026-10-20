from pathlib import Path
from typing import Protocol

from downloader_contracts.music import MusicTrack, RecognitionNotice
from src.modules.recognition.domain.records import RecognitionRecord


class RecognitionData(Protocol):
    async def protected_artifacts(self) -> tuple[str, ...]: ...
    async def active_inputs(self) -> tuple[tuple[int, str], ...]: ...
    async def by_key(
        self, owner: int, key: str
    ) -> RecognitionRecord | None: ...
    async def get(
        self, id: str, lock: bool = False
    ) -> RecognitionRecord | None: ...
    async def admit(self, record: RecognitionRecord) -> None: ...
    async def claim(self, id: str, token: str) -> RecognitionRecord | None: ...
    async def finish(
        self,
        id: str,
        token: str,
        track: MusicTrack | None,
        error: str | None,
        matches: tuple[MusicTrack, ...] = (),
    ) -> None: ...


class AudioRecognizer(Protocol):
    async def recognize(
        self, path: Path, checksum: Path
    ) -> MusicTrack | None: ...


class IRecognition(Protocol):
    async def search_sources(
        self, owner: int, key: str, query: str, message_id: int | None = None
    ) -> RecognitionRecord: ...
    async def create_upload(
        self,
        owner: int,
        key: str,
        upload_id: str,
        digest: str,
        message_id: int | None = None,
    ) -> RecognitionRecord: ...
    async def create(
        self, owner: int, key: str, url: str, message_id: int | None = None
    ) -> RecognitionRecord: ...
    async def get(self, owner: int, id: str) -> RecognitionRecord: ...


class RecognitionNotices(Protocol):
    async def recognition_result(self, notice: RecognitionNotice) -> None: ...


class IRecognitionMaintenance(Protocol):
    async def protected_artifacts(self) -> tuple[str, ...]: ...
    async def active_inputs(self) -> tuple[tuple[int, str], ...]: ...
