from typing import Protocol

from src.apps.core.access.tokens.domain.results.issued import IssuedToken


class IProcessAccess(Protocol):
    async def issue(
        self, profile_id: int, download_id: int
    ) -> IssuedToken: ...

    async def verify(self, download_id: int, token: str) -> int: ...
