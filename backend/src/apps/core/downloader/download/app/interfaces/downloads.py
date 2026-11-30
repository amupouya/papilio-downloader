from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.core.downloader.download.domain.models.files import DownloadItem
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat


class IDownload(Protocol):
    def store(
        self,
        target: LinkTarget,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[DownloadItem]: ...
