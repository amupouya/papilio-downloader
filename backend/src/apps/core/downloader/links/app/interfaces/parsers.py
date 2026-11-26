from collections.abc import Iterator
from typing import Protocol

from src.apps.core.downloader.links.domain.results.addresses import LinkAddress


class IURLParser(Protocol):
    def parse(self, url: str) -> LinkAddress: ...


class ITextLinkParser(Protocol):
    def extract(self, text: str) -> Iterator[tuple[int, str]]: ...
