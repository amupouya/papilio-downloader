import asyncio
import logging
from datetime import datetime, timedelta, timezone

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.messaging import Message
from src.modules.messaging.outbox.interfaces import (
    MessageTransport,
    OutboxData,
)

logger = logging.getLogger(__name__)


class Outbox:
    def __init__(self, data: OutboxData, transport: MessageTransport):
        self.data, self.transport = data, transport

    @transactional
    async def add(self, messages: tuple[Message, ...]) -> None:
        await self.data.add(
            messages, datetime.now(timezone.utc).replace(tzinfo=None)
        )

    @transactional
    async def get(self, id: str) -> Message | None:
        return await self.data.get(id)

    @transactional
    async def _claim(self, id: str | None = None) -> tuple[Message, ...]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return await self.data.claim(
            now, now + timedelta(seconds=30), 20 if id is None else 1, id
        )

    async def publish(self, id: str) -> None:
        try:
            messages = await self._claim(id)
            await asyncio.gather(
                *(self._send(message) for message in messages)
            )
        except Exception as error:
            logger.warning(
                "Committed outbox intent retained: %s", type(error).__name__
            )

    async def flush(self) -> None:
        messages = await self._claim()
        await asyncio.gather(*(self._send(message) for message in messages))

    async def _send(self, message: Message) -> None:
        try:
            async with asyncio.timeout(2):
                await self.transport.publish(message)
        except Exception as error:
            # No source URLs, credentials or raw transport errors in logs.
            logger.warning(
                "Outbox publication deferred: %s", type(error).__name__
            )

    @transactional
    async def defer(self, id: str, until: datetime) -> None:
        await self.data.defer(id, until)

    @transactional
    async def acknowledge(self, id: str) -> None:
        await self.data.acknowledge(id)

    @transactional
    async def resume(self, ids: tuple[str, ...]) -> None:
        await self.data.resume(
            ids, datetime.now(timezone.utc).replace(tzinfo=None)
        )
