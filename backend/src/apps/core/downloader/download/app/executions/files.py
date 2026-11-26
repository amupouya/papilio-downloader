from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadFileStorage,
)
from src.apps.core.downloader.download.domain.results.files import (
    DownloadFailed,
    DownloadItem,
)
from src.apps.core.downloader.download.domain.results.selections import (
    DownloadMember,
)
from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDownloaderMedia,
)
from src.shared.media.errors import MediaSourceError


class DownloadTransfer:
    def __init__(
        self, media: IDownloaderMedia, storage: IDownloadFileStorage
    ) -> None:
        """Bind the media and storage ports without opening a stream."""
        self.media = media
        self.storage = storage

    async def store(
        self,
        position: int,
        member: DownloadMember,
        *,
        download_id: int | None = None,
    ) -> DownloadItem:
        """Consume one selected file within its source scope.

        Args:
            position: One-based position in the source collection.
            member: An asset, an open body, or a definite source rejection.
            download_id: Owning job when a queued upload is needed.
        Returns:
            A committed file reference, or an unavailable source outcome.
        Raises:
            Exception: Storage or unexpected source failure, without retry.
        """
        if member.kind == "unavailable":
            result: DownloadItem = DownloadFailed(position, member.reason)
        else:
            try:
                if member.kind == "borrowed":
                    result = await self.storage.store_borrowed(
                        position, member, download_id=download_id
                    )
                else:
                    async with self.media.open(member.asset) as body:
                        result = await self.storage.store_asset(
                            position,
                            member.asset,
                            body,
                            download_id=download_id,
                        )
            except MediaSourceError as error:
                result = DownloadFailed(position, str(error))
        return result
