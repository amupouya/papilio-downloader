from typing import Protocol

from src.apps.core.downloader.links.domain.results.addresses import LinkAddress
from src.apps.core.downloader.links.domain.results.targets import LinkTarget


class ILinkRouter(Protocol):
    def route(self, address: LinkAddress) -> LinkTarget: ...
