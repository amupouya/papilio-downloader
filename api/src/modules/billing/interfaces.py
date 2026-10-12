from datetime import datetime
from typing import Protocol

from src.modules.billing.domain.errors import QuotaExceeded
from src.modules.billing.domain.models import (
    QuotaBucketModel,
    QuotaReservationModel,
)

__all__ = ["Quotas", "QuotaExceeded", "Buckets", "Reservations", "Subscribers"]


class Subscribers(Protocol):
    async def anchor(self, owner: int, now: datetime) -> datetime: ...


class Buckets(Protocol):
    async def current(
        self,
        owner: int,
        period: int,
        limit: int,
        expires: datetime,
    ) -> QuotaBucketModel: ...
    async def adjust(self, id: int, reserved: int, consumed: int) -> None: ...


class Reservations(Protocol):
    async def create(
        self, data: QuotaReservationModel
    ) -> QuotaReservationModel: ...
    async def get(self, job_id: str) -> QuotaReservationModel: ...
    async def change(self, job_id: str, state: str, consumed: int) -> None: ...


class Quotas(Protocol):
    async def reserve(
        self, job_id: str, owner_id: int, amount: int
    ) -> None: ...

    async def settle(self, job_id: str, consumed: int) -> None: ...

    async def record_delivery(self, job_id: str, consumed: int) -> None: ...

    async def usage(self, owner_id: int) -> dict[str, int]: ...
