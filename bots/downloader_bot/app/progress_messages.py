import asyncio
import time
from collections.abc import Callable

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.screens import Screen
from downloader_bot.interfaces import RemoteDownloads, TelegramMessages
from downloader_contracts.api import JobView, ProgressNotice


class ProgressMessages:
    def __init__(
        self,
        remote: RemoteDownloads,
        telegram: TelegramMessages,
        render: Callable[[JobView], Screen],
    ):
        self.remote, self.telegram = remote, telegram
        self.render = render
        self.lock = asyncio.Lock()
        self.painted: dict[tuple[int, int], tuple[float, str, str]] = {}

    async def update(
        self, notice: ProgressNotice, force: bool = False
    ) -> bool:
        async with self.lock:
            try:
                job = await self.remote.get(
                    notice.owner_id, str(notice.job.id)
                )
            except (DownloadRequestFailed, ValueError):
                return False
            if job.status_message_id != notice.message_id:
                return False
            screen = self.render(job)
            key = (notice.owner_id, notice.message_id)
            previous = self.painted.get(key)
            now = time.monotonic()
            if previous is not None:
                at, status, text = previous
                if text == screen.text:
                    return True
                if not force and status == job.status and now - at < 3:
                    return True
            updated = await self.telegram.edit(
                notice.owner_id, notice.message_id, screen
            )
            if updated:
                self.painted[key] = (now, job.status, screen.text)
                if len(self.painted) > 128:
                    self.painted.pop(next(iter(self.painted)))
            return updated
