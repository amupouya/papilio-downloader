"""PostgreSQL contracts consumed by the application services."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from papilio.schemas.results import PagedType

from src.apps.core.access.auth.domain.models.db import SessionModel


class ISessionRepository(Protocol):
    async def create(self, session: SessionModel) -> None: ...

    async def exists(
        self, user_id: int, id: UUID, *, now: datetime
    ) -> bool: ...

    async def list(
        self, user_id: int, *, now: datetime, limit: int, offset: int
    ) -> PagedType[SessionModel]: ...

    async def remove_expired(self, *, now: datetime, limit: int) -> int: ...

    async def revoke(
        self, user_id: int, id: UUID, *, now: datetime
    ) -> bool: ...

    async def revoke_others(
        self, user_id: int, id: UUID, *, now: datetime
    ) -> int: ...

    async def rotate(
        self, user_id: int, id: UUID, *, now: datetime, expires_at: datetime
    ) -> bool: ...
