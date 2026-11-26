from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.core.downloader.download.domain.results.files import DownloadItem


class IDownload(Protocol):
    def store(
        self,
        url: str,
        *,
        download_id: int | None = None,
    ) -> AsyncGenerator[DownloadItem]: ...
