from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.core.downloader.download.domain.models.selections import (
    DownloadMember,
)
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat


class IDownloadPreparation(Protocol):
    def prepare(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[DownloadMember]: ...
