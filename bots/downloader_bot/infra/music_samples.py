import asyncio
import shutil
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from downloader_bot.domain.errors import DownloadRequestFailed


class TelegramMusicSamples:
    def __init__(self, bot: Bot, max_bytes: int = 16_000_000):
        self.bot, self.max_bytes = bot, max_bytes
        self.slots = asyncio.Semaphore(1)

    @asynccontextmanager
    async def file(self, file_id: str, size: int | None):
        if size is None or size > self.max_bytes:
            raise DownloadRequestFailed("recognition_sample_too_large")
        async with asyncio.timeout(90), self.slots:
            directory = Path(
                await asyncio.to_thread(
                    tempfile.mkdtemp, prefix="papilio-music-"
                )
            )
            try:
                path = directory / "sample.dat"
                await self.bot.download(file_id, destination=path, timeout=30)
                if (
                    await asyncio.to_thread(lambda: path.stat().st_size)
                    > self.max_bytes
                ):
                    raise DownloadRequestFailed("recognition_sample_too_large")
                yield path
            except (TelegramAPIError, OSError, TimeoutError):
                raise DownloadRequestFailed(
                    "recognition_unavailable"
                ) from None
            finally:
                await asyncio.to_thread(
                    shutil.rmtree, directory, ignore_errors=True
                )
