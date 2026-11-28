from typing import Protocol

from src.apps.core.downloader.links.domain.results.formats import FormatOffer


class IFormatOptions(Protocol):
    def for_text(self, text: str) -> FormatOffer | None: ...
