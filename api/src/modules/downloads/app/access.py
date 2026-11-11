from downloader_contracts.access import DownloadAccessView
from src.config.settings import Runtime
from src.modules.downloads.domain.records import Rejected
from src.modules.downloads.interfaces import IDownloadMembership


class DownloadAccess:
    def __init__(self, membership: IDownloadMembership, config: Runtime):
        self.membership, self.config = membership, config

    async def check(self, owner: int) -> DownloadAccessView:
        if owner <= 0:
            raise Rejected("not_found")
        channel = self.config.required_download_channel
        if channel is None:
            return DownloadAccessView(status="not_required")
        result = await self.membership.membership(owner, channel)
        return DownloadAccessView(channel=channel, status=result.status)

    async def require(self, owner: int) -> None:
        result = await self.check(owner)
        if result.status == "unavailable":
            raise Rejected("membership_unavailable")
        if result.status not in {"member", "not_required"}:
            raise Rejected("membership_required")
