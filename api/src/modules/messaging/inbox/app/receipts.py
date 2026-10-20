from datetime import datetime, timedelta, timezone
from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from src.modules.messaging.inbox.interfaces import InboxData
from src.modules.messaging.outbox.public import IOutbox


class Inbox:
    def __init__(self, data: InboxData, outbox: IOutbox, lease_seconds: int):
        self.data, self.outbox, self.lease_seconds = (
            data,
            outbox,
            lease_seconds,
        )

    @transactional
    async def owns(self, id: str, group: str, token: str) -> bool:
        return await self.data.owns(id, group, token)

    @transactional
    async def begin(self, id: str, group: str) -> str | None:
        message = await self.outbox.get(id)
        if message is None or message.group != group:
            raise ValueError("message_group_mismatch")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        until = now + timedelta(seconds=self.lease_seconds)
        token = str(uuid4())
        if not await self.data.claim(id, group, token, now, until):
            return None
        await self.outbox.defer(id, until)
        return token

    @transactional
    async def finish(self, id: str, group: str, token: str) -> None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if await self.data.finish(id, group, token, True, now):
            await self.outbox.acknowledge(id)

    @transactional
    async def retry(self, id: str, group: str, token: str) -> None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        until = now + timedelta(seconds=30)
        if await self.data.finish(id, group, token, False, until):
            await self.outbox.defer(id, until)

    @transactional
    async def extend(
        self, id: str, group: str, token: str, seconds: int
    ) -> None:
        until = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(
            seconds=seconds
        )
        if await self.data.extend(id, group, token, until):
            await self.outbox.defer(id, until)
