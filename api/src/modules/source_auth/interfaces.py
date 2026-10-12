from datetime import datetime
from typing import Protocol

from pydantic import SecretBytes

from src.modules.source_auth.domain.changes import (
    CheckClaim,
    SessionImport,
    SessionUpdate,
)
from src.modules.source_auth.domain.records import (
    ProbeResult,
    SessionCredential,
    SessionRecord,
)

__all__ = [
    "SessionCredential",
    "ISourceSessions",
    "SessionData",
    "SessionCipher",
    "SessionProbe",
]


class SessionData(Protocol):
    async def by_alias(
        self, provider: str, alias: str
    ) -> SessionRecord | None: ...
    async def get(
        self, id: str, lock: bool = False
    ) -> SessionRecord | None: ...
    async def import_session(self, change: SessionImport) -> None: ...
    async def claim(
        self, id: str, version: int, change: CheckClaim
    ) -> bool: ...
    async def change(
        self,
        id: str,
        version: int,
        change: SessionUpdate,
        check_token: str | None = None,
    ) -> bool: ...
    async def due(
        self, now: datetime, statuses: tuple[str, ...], limit: int
    ) -> list[str]: ...


class SessionCipher(Protocol):
    def seal(self, value: bytes, provider: str, alias: str) -> str: ...
    def open(
        self, value: str, key_id: str, provider: str, alias: str
    ) -> bytes: ...


class SessionProbe(Protocol):
    async def verify(self, material: SessionCredential) -> ProbeResult: ...


class ISourceSessions(Protocol):
    async def request_check(self, material: SessionCredential) -> bool: ...
    async def checkout(
        self, provider: str, alias: str
    ) -> SessionCredential | None: ...
    async def renewed(
        self, material: SessionCredential, cookies: SecretBytes
    ) -> bool: ...
    async def due(self) -> list[str]: ...
    async def check(self, id: str) -> bool: ...
