from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.core.downloader.download.domain.models.selections import (
    SourceSelection,
)
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.shared.enums.channels import DownloadChannel


class IDownloadSource(Protocol):
    @property
    def channel(self) -> DownloadChannel: ...

    def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SourceSelection]: ...
