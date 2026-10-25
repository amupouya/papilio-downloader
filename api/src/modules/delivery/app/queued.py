from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid5

from papilio.infra.db.tools.decorators import transactional

from src.config.settings import Runtime
from src.modules.delivery.domain.models import DeliveryWorkModel
from src.modules.delivery.domain.queued import WorkChange, delivery_event
from src.modules.delivery.interfaces import IDeliveryWorkData


class QueuedDelivery:
    def __init__(self, data: IDeliveryWorkData, config: Runtime):
        self.data, self.config = data, config

    @transactional
    async def committed(self, job: str, token: str):
        id = str(uuid5(UUID(token), "delivery-work"))
        work = await self.data.read(id)
        if work is None or work.job_id != job or work.artifact_token != token:
            return None
        event = delivery_event(id, 0, bool(work.references))
        linked = await self.data.resolve(event.aggregate_id)
        return event if linked == id else None

    @transactional
    async def stage(
        self,
        job: str,
        artifact_token: str,
        item_count: int,
        references,
        public_cache: bool = False,
    ):
        id = str(uuid5(UUID(artifact_token), "delivery-work"))
        row = DeliveryWorkModel(
            id=id,
            job_id=job,
            artifact_token=artifact_token,
            item_count=item_count,
            references=references,
            public_cache=public_cache,
            created_at=datetime.now(UTC).replace(tzinfo=None),
        )
        await self.data.stage(row)
        actual = await self.data.read(id, lock=True)
        if actual is None or (
            actual.job_id,
            actual.artifact_token,
            actual.item_count,
            actual.references,
            actual.public_cache,
        ) != (
            row.job_id,
            row.artifact_token,
            row.item_count,
            row.references,
            row.public_cache,
        ):
            raise ValueError("delivery_handoff_conflict")
        event = delivery_event(id, 0, bool(references))
        await self.data.stage_step(event.aggregate_id, id, 0)
        return event

    @transactional
    async def resolve(
        self, step: str, lock: bool = False
    ) -> DeliveryWorkModel | None:
        id = await self.data.resolve(step)
        row = await self.data.read(id, lock) if id else None
        return row

    @transactional
    async def get(
        self, id: str, lock: bool = False
    ) -> DeliveryWorkModel | None:
        row = await self.data.read(id, lock)
        return row

    @transactional
    async def claim(self, id: str, token: str) -> DeliveryWorkModel | None:
        row = await self.data.read(id, lock=True)
        if row is None or row.status != "queued":
            return None
        row.status = "sending"
        row.attempt_token = token
        row.lease_until = datetime.now(UTC).replace(tzinfo=None) + timedelta(
            seconds=self.config.delivery_seconds + 60
        )
        await self.data.change(
            id,
            WorkChange(
                status=row.status,
                cursor=row.cursor,
                attempt_token=token,
                lease_until=row.lease_until,
            ),
        )
        return row

    @transactional
    async def finish_item(self, id: str, token: str, outcome: str):
        row = await self.data.read(id, lock=True)
        if (
            row is None
            or row.status != "sending"
            or row.attempt_token != token
        ):
            return None
        cursor = row.cursor + (outcome == "sent")
        status = (
            "queued"
            if outcome == "sent" and cursor < row.item_count
            else "completed"
            if outcome == "sent"
            else outcome
        )
        await self.data.change(id, WorkChange(status=status, cursor=cursor))
        if status != "queued":
            return None
        event = delivery_event(id, cursor, bool(row.references))
        await self.data.stage_step(event.aggregate_id, id, cursor)
        return event

    @transactional
    async def recover(self) -> None:
        rows = await self.data.stale(datetime.now(UTC).replace(tzinfo=None))
        # The bounded DB write is a single statement, not a send retry.
        if rows:
            await self.data.expire(tuple(row.id for row in rows))
