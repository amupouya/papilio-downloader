from datetime import UTC, datetime, timedelta
from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.reminders import (
    MembershipResult,
    ReminderPreference,
    ReminderResult,
)
from src.config.settings import Runtime
from src.modules.engagement.domain.models import (
    ReminderCampaignModel,
    ReminderDeliveryModel,
)
from src.modules.engagement.domain.policy import (
    due_campaigns,
    recovered_status,
)
from src.modules.engagement.interfaces import IEngagementStore


def utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


class EngagementCommands:
    def __init__(self, store: IEngagementStore, config: Runtime):
        self.store, self.policy = store, config.reminders

    @transactional
    async def register(self, owner: int) -> ReminderPreference:
        await self.store.register(owner)
        row = await self.store.audience(owner)
        if row is None:
            raise RuntimeError("Audience registration failed")
        return ReminderPreference(enabled=row.enabled)

    @transactional
    async def preference(
        self, owner: int, enabled: bool
    ) -> ReminderPreference:
        await self.store.register(owner)
        row = await self.store.audience(owner, lock=True)
        if row is None:
            raise RuntimeError("Audience registration failed")
        row.enabled = enabled
        await self.store.save_audience(row)
        return ReminderPreference(enabled=enabled)

    @transactional
    async def plan(self, now: datetime | None = None) -> int:
        now = now or utc_now()
        if now.tzinfo is not None:
            now = now.astimezone(UTC).replace(tzinfo=None)
        if self.policy.channel is None:
            return 0
        count = 0
        for id, kind, day, deadline in due_campaigns(self.policy, now):
            row = await self.store.campaign(
                ReminderCampaignModel(
                    id=id,
                    kind=kind,
                    day=day,
                    channel=self.policy.channel,
                    ceiling=await self.store.maximum(),
                    next_batch_at=now,
                    deadline=deadline,
                )
            )
            if row.planned or row.next_batch_at > now:
                continue
            owners = await self.store.members(
                row.cursor, row.ceiling, self.policy.batch_size
            )
            if owners:
                row.batch += 1
                await self.store.insert_deliveries(
                    [
                        ReminderDeliveryModel(
                            id=f"{id}:{owner}",
                            campaign_id=id,
                            owner_id=owner,
                            kind=kind,
                            channel=row.channel,
                            batch=row.batch,
                            due_at=now,
                            deadline=row.deadline,
                        )
                        for owner in owners
                    ]
                )
                row.cursor = owners[-1]
                count += len(owners)
            row.planned = len(owners) < self.policy.batch_size
            row.next_batch_at = now + timedelta(
                seconds=self.policy.batch_pause_seconds
            )
            await self.store.save_campaign(row)
        return count

    @transactional
    async def recover(self) -> None:
        now = utc_now()
        for row in await self.store.stale(now):
            row.status = (
                "expired"
                if row.status == "queued"
                else recovered_status(row.status)
            )
            row.token = None
            row.lease_until = None
            await self.store.save_delivery(row)

    @transactional
    async def claim(self) -> ReminderDeliveryModel | None:
        if not self.policy.enabled:
            return None
        now = utc_now()
        for _ in range(20):
            row = await self.store.next_delivery(now)
            if row is None:
                return None
            person = await self.store.audience(row.owner_id)
            if person is not None and person.enabled and not person.blocked:
                break
            row.status = "skipped"
            await self.store.save_delivery(row)
        else:
            return None
        row.status = "checking"
        row.token = str(uuid4())
        row.lease_until = now + timedelta(seconds=90)
        claimed = ReminderDeliveryModel.model_validate(row.model_dump())
        await self.store.save_delivery(row)
        return claimed

    @transactional
    async def prepare_send(
        self, id: str, token: str, member: MembershipResult
    ) -> bool:
        row = await self.store.delivery(id)
        if row is None or row.token != token or row.status != "checking":
            return False
        now = utc_now()
        if row.lease_until is None or row.lease_until <= now:
            return False
        person = await self.store.audience(row.owner_id)
        if (
            not self.policy.enabled
            or row.channel != self.policy.channel
            or row.deadline <= now
            or person is None
            or not person.enabled
            or person.blocked
        ):
            row.status = "skipped"
        elif row.kind == "channel" and member.status == "unavailable":
            row.status = "queued"
            row.due_at = now + timedelta(seconds=300)
        elif row.kind == "channel" and member.status != "nonmember":
            row.status = "skipped"
        else:
            row.status = "sending"
            row.lease_until = now + timedelta(seconds=90)
        ready = row.status == "sending"
        await self.store.save_delivery(row)
        return ready

    @transactional
    async def finish(
        self, id: str, token: str, result: ReminderResult
    ) -> None:
        row = await self.store.delivery(id)
        if row is None or row.token != token or row.status != "sending":
            return
        row.status = result.outcome
        if result.outcome == "sent" and result.receipt is None:
            row.status = "unknown"
        elif result.outcome == "retry":
            row.status = "queued"
            row.due_at = utc_now() + timedelta(seconds=result.retry_after)
        row.receipt = result.receipt
        row.lease_until = None
        await self.store.save_delivery(row)
        if result.blocked:
            person = await self.store.audience(row.owner_id, lock=True)
            if person:
                person.blocked = True
                await self.store.save_audience(person)
