from src.apps.core.downloader.links.app.interfaces.parsers import (
    ITextLinkParser,
    IURLParser,
)
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.apps.core.downloader.links.app.interfaces.routes import ILinkRouter
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.results.targets import (
    LinkMatch,
    LinkTarget,
)
from src.shared.enums.channels import DownloadChannel


class LinkQueries:
    _MAX_REDIRECTS = 5

    def __init__(
        self,
        parser: IURLParser,
        text_parser: ITextLinkParser,
        redirects: ILinkRedirect,
        router: ILinkRouter,
    ) -> None:
        self.parser = parser
        self.text_parser = text_parser
        self.redirects = redirects
        self.router = router

    def resolve(self, url: str) -> LinkTarget:
        """Classify an input URL without issuing a network request."""
        return self.router.route(self.parser.parse(url))

    async def resolve_final(self, url: str) -> LinkTarget:
        """Classify one input and follow it only if it is an opaque link."""
        current = self.resolve(url)
        channel = current.channel
        seen: set[str] = set()
        for _ in range(self._MAX_REDIRECTS):
            if current.operation is not LinkOperation.REDIRECT:
                return current
            if current.url in seen:
                raise LinkError("short_link_cycle")
            seen.add(current.url)
            location = await self.redirects.location(current.url)
            current = self.resolve(location)
            if (
                channel is not DownloadChannel.PH
                and current.channel is not channel
            ):
                raise LinkError("unexpected_short_link_destination")
        if current.operation is LinkOperation.REDIRECT:
            raise LinkError("short_link_redirect_limit")
        return current

    def scan(self, text: str) -> tuple[LinkMatch, ...]:
        """Keep URL matches and failures in their original message order."""
        matches: list[LinkMatch] = []
        for offset, url in self.text_parser.extract(text):
            try:
                target = self.resolve(url)
            except LinkError as error:
                matches.append(LinkMatch(offset, error=str(error)))
            else:
                matches.append(LinkMatch(offset, target=target))
        return tuple(matches)
