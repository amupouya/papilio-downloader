from papilio_tasks.apps.events.publishers.base import publish

from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.downloader.links.infra.broker.publishers import (
    link_resolved,
)


class LinkResolution:
    def __init__(self, queries: ILinkInspectionService) -> None:
        self.queries = queries

    @publish(link_resolved, select=lambda target: target)
    async def resolve(self, url: str) -> LinkTarget:
        """Resolve one link and publish its final routing result.

        Args:
            url: A single input link, including accepted short forms.
        Returns:
            The channel, operation and arguments after publication succeeds.
        Raises:
            LinkError: The link or a redirect destination is unsupported.
            Exception: JetStream could not confirm publication.
        """
        target = await self.queries.resolve_final(url)
        return target
