from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.core.downloader.download.domain.results.selections import (
    DownloadMember,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget


class IDownloadPreparation(Protocol):
    def prepare(
        self, target: LinkTarget
    ) -> AsyncGenerator[DownloadMember]: ...
