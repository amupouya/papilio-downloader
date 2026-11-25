from typing import Protocol

from src.apps.core.downloader.download.domain.results.files import (
    DownloadStored,
)
from src.shared.media.results import MediaAsset, MediaBody


class IDownloadFileStorage(Protocol):
    async def store(
        self, position: int, asset: MediaAsset, body: MediaBody
    ) -> DownloadStored: ...
