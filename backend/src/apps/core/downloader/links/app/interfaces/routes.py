from typing import Protocol

from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.domain.models.events import LinkTarget


class ILinkRouter(Protocol):
    def route(self, address: LinkAddress) -> LinkTarget: ...
