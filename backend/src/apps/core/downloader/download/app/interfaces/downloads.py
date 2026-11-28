from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.core.downloader.download.domain.results.files import DownloadItem
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.media.formats.domain.options import OutputFormat


class IDownload(Protocol):
    def store(
        self,
        target: LinkTarget,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[DownloadItem]: ...
