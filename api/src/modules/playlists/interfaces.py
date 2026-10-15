from typing import Protocol

from src.modules.downloads.interfaces import JobRecord
from src.modules.playlists.domain.records import PlaylistRecord


class PlaylistData(Protocol):
    async def gate(self) -> None: ...
    async def by_key(self, owner: int, key: str) -> PlaylistRecord | None: ...
    async def list(self, owner: int) -> tuple[PlaylistRecord, ...]: ...
    async def get(self, owner: int, id: str) -> PlaylistRecord | None: ...
    async def insert(self, record: PlaylistRecord, key: str) -> None: ...
    async def save(self, record: PlaylistRecord) -> None: ...


class PlaylistShareRecord(Protocol):
    playlist_id: str
    owner_id: int
    token: str
    allow_add: bool
    revoked: bool


class PlaylistShareData(Protocol):
    async def get(self, id: str) -> PlaylistShareRecord | None: ...
    async def by_token(
        self, token: str, lock: bool = True
    ) -> PlaylistShareRecord | None: ...
    async def save(self, share: PlaylistShareRecord) -> None: ...


class IPlaylists(Protocol):
    async def create(
        self, owner: int, key: str, title: str
    ) -> PlaylistRecord: ...
    async def list(self, owner: int) -> tuple[PlaylistRecord, ...]: ...
    async def get(self, owner: int, id: str) -> PlaylistRecord: ...
    async def add(
        self, owner: int, id: str, revision: int, urls: tuple[str, ...]
    ) -> PlaylistRecord: ...
    async def rename(
        self, owner: int, id: str, revision: int, title: str
    ) -> PlaylistRecord: ...
    async def remove(
        self, owner: int, id: str, revision: int, position: int
    ) -> PlaylistRecord: ...
    async def move(
        self, owner: int, id: str, revision: int, position: int, target: int
    ) -> PlaylistRecord: ...
    async def delete(self, owner: int, id: str, revision: int) -> None: ...
    async def download(
        self,
        owner: int,
        id: str,
        revision: int,
        key: str,
        message_id: int | None,
    ) -> JobRecord: ...
    async def add_library_item(
        self,
        owner: int,
        playlist_id: str,
        item_id: str,
        revision: int,
    ) -> PlaylistRecord: ...
    async def download_new(
        self,
        owner: int,
        id: str,
        revision: int,
        key: str,
        message_id: int | None,
    ) -> JobRecord: ...
    async def retry_failed(
        self,
        owner: int,
        job_id: str,
        key: str,
        message_id: int | None,
    ) -> JobRecord: ...
