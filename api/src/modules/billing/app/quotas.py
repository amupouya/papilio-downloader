from datetime import datetime, timedelta, timezone

from papilio.infra.db.tools.decorators import transactional

from src.modules.billing.domain.errors import QuotaExceeded
from src.modules.billing.domain.models import (
    QuotaBucketModel,
    QuotaReservationModel,
)
from src.modules.billing.domain.plans import PlanCode, quota_bytes
from src.modules.billing.interfaces import Buckets, Reservations, Subscribers


class QuotaCommands:
    def __init__(
        self,
        subscribers: Subscribers,
        buckets: Buckets,
        reservations: Reservations,
    ):
        self.subscribers = subscribers
        self.buckets = buckets
        self.reservations = reservations

    async def _bucket(self, owner: int) -> QuotaBucketModel:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        anchor = await self.subscribers.anchor(owner, now)
        period = max(0, (now - anchor).days // 30)
        bucket = await self.buckets.current(
            owner,
            period,
            quota_bytes(PlanCode.FREE),
            anchor + timedelta(days=30 * (period + 1)),
        )
        return bucket

    @transactional
    async def reserve(
        self, job_id: str, owner_id: int, amount: int, *, exempt: bool = False
    ) -> None:
        if amount <= 0:
            raise ValueError("Reservation must be positive")
        bucket = await self._bucket(owner_id)
        if (
            not exempt
            and bucket.consumed + bucket.reserved + amount > bucket.limit_bytes
        ):
            raise QuotaExceeded("quota_exceeded")
        await self.reservations.create(
            QuotaReservationModel(
                job_id=job_id,
                bucket_id=bucket.id,
                amount=amount,
                exempt=exempt,
            )
        )
        if not exempt:
            await self.buckets.adjust(bucket.id, reserved=amount, consumed=0)

    @transactional
    async def record_delivery(self, job_id: str, consumed: int) -> None:
        reservation = await self.reservations.get(job_id)
        if not reservation.consumed <= consumed <= reservation.amount:
            raise ValueError("Invalid quota evidence")
        if reservation.state != "held":
            if consumed != reservation.consumed:
                raise ValueError("Reservation is closed")
            return
        delta = consumed - reservation.consumed
        if not reservation.exempt:
            await self.buckets.adjust(
                reservation.bucket_id, reserved=-delta, consumed=delta
            )
        await self.reservations.change(job_id, "held", consumed)

    @transactional
    async def settle(self, job_id: str, consumed: int) -> None:
        reservation = await self.reservations.get(job_id)
        if reservation.state != "held":
            return
        if not reservation.consumed <= consumed <= reservation.amount:
            raise ValueError("Invalid quota settlement")
        if not reservation.exempt:
            await self.buckets.adjust(
                reservation.bucket_id,
                reserved=-(reservation.amount - reservation.consumed),
                consumed=consumed - reservation.consumed,
            )
        await self.reservations.change(
            job_id, "committed" if consumed else "released", consumed
        )

    @transactional
    async def remaining_reservation(self, job_id: str) -> int:
        reservation = await self.reservations.get(job_id)
        return (
            reservation.amount - reservation.consumed
            if reservation.state == "held"
            else 0
        )

    @transactional
    async def usage(self, owner_id: int) -> dict[str, int]:
        bucket = await self._bucket(owner_id)
        return {
            "limit_bytes": bucket.limit_bytes,
            "consumed": bucket.consumed,
            "reserved": bucket.reserved,
        }
