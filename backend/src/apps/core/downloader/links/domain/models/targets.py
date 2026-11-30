from dataclasses import dataclass

from src.apps.core.downloader.links.domain.models.events import LinkTarget


@dataclass(frozen=True, slots=True)
class LinkMatch:
    offset: int
    target: LinkTarget | None = None
    error: str | None = None
