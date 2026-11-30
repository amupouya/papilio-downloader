from typing import Protocol

from src.apps.core.downloader.process.domain.results.views import (
    AdminProcess,
    PublicProcess,
)


class IProgressReaderService(Protocol):
    async def admin(
        self, profile_id: int, download_id: int
    ) -> AdminProcess: ...

    async def public(
        self, profile_id: int, download_id: int
    ) -> PublicProcess: ...
