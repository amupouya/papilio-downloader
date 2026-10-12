import asyncio
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.screens import Screen
from downloader_bot.interfaces import RemoteDownloads, TelegramMessages
from downloader_contracts.api import JobView, ProgressNotice


@dataclass
class CardUpdates:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    users: int = 0
    painted: tuple[float, str, str] | None = None


class ProgressMessages:
    def __init__(
        self,
        remote: RemoteDownloads,
        telegram: TelegramMessages,
        render: Callable[[JobView], Screen],
        interval: float = 2,
    ):
        self.remote, self.telegram = remote, telegram
        self.render, self.interval = render, interval
        self.cards: dict[tuple[int, int], CardUpdates] = {}

    async def update(
        self, notice: ProgressNotice, force: bool = False
    ) -> bool:
        key = (notice.owner_id, notice.message_id)
        if key not in self.cards:
            if len(self.cards) >= 128:
                idle = next(
                    (
                        key
                        for key, card in self.cards.items()
                        if not card.users
                    ),
                    None,
                )
                if idle is None:
                    return False
                self.cards.pop(idle)
            self.cards[key] = CardUpdates()
        card = self.cards[key]
        card.users += 1
        try:
            async with card.lock:
                updated = await self.paint(notice, card, force)
                return updated
        finally:
            card.users -= 1

    async def paint(
        self, notice: ProgressNotice, card: CardUpdates, force: bool
    ) -> bool:
        try:
            job = await self.remote.get(notice.owner_id, str(notice.job.id))
            if job.status_message_id != notice.message_id:
                return False
            screen = self.render(job)
            if card.painted is not None:
                at, status, text = card.painted
                if text == screen.text:
                    return True
                delay = self.interval - (time.monotonic() - at)
                if not force and status == job.status and delay > 0:
                    # Keep the pending change, then read current authoritative
                    # state so a late progress event cannot repaint completion.
                    await asyncio.sleep(delay)
                    job = await self.remote.get(
                        notice.owner_id, str(notice.job.id)
                    )
                    if job.status_message_id != notice.message_id:
                        return False
                    screen = self.render(job)
                    if screen.text == text:
                        return True
        except (DownloadRequestFailed, ValueError):
            return False
        updated = await self.telegram.edit(
            notice.owner_id, notice.message_id, screen
        )
        if updated:
            card.painted = (time.monotonic(), job.status, screen.text)
        return updated
