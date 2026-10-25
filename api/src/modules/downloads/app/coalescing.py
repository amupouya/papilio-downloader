"""Durable duplicate preparation with independent ownership and billing."""

from dataclasses import replace

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.messaging import Message
from src.config.settings import Runtime
from src.modules.delivery.interfaces import ITelegramReferences
from src.modules.downloads.app.publishers import admitted_message
from src.modules.downloads.domain.messages import coalesce_message
from src.modules.downloads.domain.records import JobRecord
from src.modules.downloads.interfaces import JobData
from src.modules.messaging.outbox.public import IOutbox
from src.modules.sources.public import public_candidate


class TransferCoalescing:
    def __init__(
        self,
        data: JobData,
        references: ITelegramReferences,
        config: Runtime,
        outbox: IOutbox,
    ):
        self.data, self.references, self.config, self.outbox = (
            data,
            references,
            config,
            outbox,
        )

    async def join(self, job: JobRecord) -> JobRecord:
        # Caller holds the native transaction and global admission gate.
        if not (
            self.config.public_coalescing_enabled
            and job.pipeline
            and job.status == "queued"
            and not job.telegram_ready
            and job.playlist is None
            and job.parent_id is None
        ):
            return job
        public = public_candidate(job.url, bool(self.config.youtube_account))
        leader = await self.data.active_transfer(
            job.owner_id, job.url, job.profile, public
        )
        return (
            replace(job, status="waiting_transfer", waiting_for=leader.id)
            if leader
            else job
        )

    @transactional
    async def _advance(self, id: str) -> tuple[Message, ...]:
        await self.data.gate()
        trigger = await self.data.get(id, lock=True)
        if trigger is None:
            return ()
        leader = (
            await self.data.get(trigger.waiting_for, lock=True)
            if trigger.waiting_for
            else trigger
        )
        if leader is None or leader.status not in {
            "completed",
            "partial",
            "failed",
            "cancelled",
            "delivery_unknown",
        }:
            return ()
        followers = await self.data.followers(leader.id)
        if not followers:
            return ()
        # Public reuse needs positive provenance and completed delivery.
        # Authenticated/signed links can reuse only their owner's reference.
        cross_owner = any(job.owner_id != leader.owner_id for job in followers)
        ready = (
            leader.status == "completed"
            and await self.references.available(
                leader.owner_id,
                leader.url,
                leader.profile,
                public_only=cross_owner,
            )
        )
        if ready:
            await self.data.release_followers(
                tuple(job.id for job in followers), True
            )
            released = tuple(
                replace(
                    job, status="queued", waiting_for=None, telegram_ready=True
                )
                for job in followers
            )
        else:
            promoted = followers[0]
            await self.data.release_followers((promoted.id,), False)
            await self.data.move_followers(leader.id, promoted.id)
            released = (
                replace(
                    promoted,
                    status="queued",
                    waiting_for=None,
                    telegram_ready=False,
                ),
            )
        messages = tuple(
            message
            for job in released
            if (message := admitted_message(job)) is not None
        )
        await self.outbox.add(messages)
        return messages

    async def _publish(self, messages: tuple[Message, ...]) -> None:
        await self.outbox.publish_many(
            tuple(message.id for message in messages)
        )

    async def advance(self, id: str) -> None:
        messages = await self._advance(id)
        await self._publish(messages)

    @transactional
    async def _recovery(self) -> tuple[Message, ...]:
        ids = await self.data.waiting_leaders()
        messages = tuple(coalesce_message(id) for id in ids)
        await self.outbox.add(messages)
        return messages

    async def recover(self) -> None:
        messages = await self._recovery()
        await self._publish(messages)
