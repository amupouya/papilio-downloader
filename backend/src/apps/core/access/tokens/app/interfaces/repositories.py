"""PostgreSQL contracts consumed by the application services."""

from datetime import datetime
from typing import Protocol

from src.apps.core.access.tokens.domain.models.db import RefreshUseModel


class IRefreshUseRepository(Protocol):
    async def insert_if_absent(self, data: RefreshUseModel) -> bool: ...

    async def remove_expired(self, *, before: datetime, limit: int) -> int: ...
