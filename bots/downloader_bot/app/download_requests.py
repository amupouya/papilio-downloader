from uuid import UUID

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.links import message_links
from downloader_bot.interfaces import RemoteDownloads
from downloader_contracts.api import (
    Admission,
    JobPage,
    JobView,
    LibraryPage,
    ReplayRequest,
    SourceReport,
)
from downloader_contracts.quality import DownloadProfile, MediaOptions


class DownloadRequests:
    async def media_options(self, url: str) -> MediaOptions:
        return await self.remote.media_options(url)

    async def source_report(self, owner: int) -> SourceReport:
        return await self.remote.source_report(owner)

    def __init__(self, remote: RemoteDownloads, bot_id: int):
        self.remote, self.bot_id = remote, bot_id

    async def submit(
        self,
        owner: int,
        message_id: int | str,
        text: str,
        status_message_id: int | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> JobView:
        urls = message_links(text)
        if len(urls) != 1:
            raise DownloadRequestFailed("single_link_required")
        request = Admission(
            owner_id=owner,
            request_key=f"tg:{self.bot_id}:{message_id}",
            url=urls[0],
            profile=profile,
            status_message_id=status_message_id,
        )
        try:
            job = await self.remote.admit(request)
        except DownloadRequestFailed as error:
            if str(error) != "backend_unavailable":
                raise
            job = await self.remote.admit(request)
        return job

    async def get(self, owner: int, id: str) -> JobView:
        job = await self.remote.get(owner, str(UUID(id)))
        return job

    async def page(self, owner: int, offset: int) -> JobPage:
        if not 0 <= offset <= 1_000_000:
            raise DownloadRequestFailed("not_found")
        page = await self.remote.page(owner, offset)
        return page

    async def jobs(self, owner: int) -> list[JobView]:
        jobs = await self.remote.jobs(owner)
        return jobs

    async def usage(self, owner: int) -> dict[str, int]:
        result = await self.remote.usage(owner)
        return result

    async def cancel(self, owner: int, id: str) -> None:
        try:
            job = str(UUID(id))
        except ValueError:
            raise DownloadRequestFailed("not_found") from None
        await self.remote.cancel(owner, job)

    async def library(
        self, owner: int, term: str, offset: int = 0
    ) -> LibraryPage:
        return await self.remote.library(owner, term, offset)

    async def replay(
        self, owner: int, id: str, callback_id: str, status_message_id: int
    ) -> JobView:
        item = str(UUID(id))
        body = ReplayRequest(
            request_key=f"tg:replay:{self.bot_id}:{callback_id}",
            status_message_id=status_message_id,
        )
        return await self.remote.replay(owner, item, body)
