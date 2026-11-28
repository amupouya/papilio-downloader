from dishka import Provider, Scope, provide

from src.apps.core.downloader.links.app.commands.resolution import (
    LinkResolution,
)
from src.apps.core.downloader.links.app.interfaces.formats import (
    IFormatOptions,
)
from src.apps.core.downloader.links.app.interfaces.parsers import (
    ITextLinkParser,
    IURLParser,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.apps.core.downloader.links.app.interfaces.routes import ILinkRouter
from src.apps.core.downloader.links.app.interfaces.services import (
    ILinkResolution,
)
from src.apps.core.downloader.links.app.queries.formats import FormatOptions
from src.apps.core.downloader.links.app.queries.links import LinkQueries
from src.apps.core.downloader.links.infra.http.redirects import LinkRedirect
from src.apps.core.downloader.links.infra.routes.selection import LinkRouter
from src.apps.core.downloader.links.infra.urls.parsers import (
    TextLinkParser,
    URLParser,
)
from src.shared.infra.http.network import PublicURL


class DownloaderLinksProvider(Provider):
    scope = Scope.APP

    @provide
    def parser(self) -> IURLParser:
        return URLParser(PublicURL(), LinkRouter.hosts)

    @provide
    def text_parser(self) -> ITextLinkParser:
        return TextLinkParser(LinkRouter.hosts)

    redirects = provide(LinkRedirect, provides=ILinkRedirect)
    router = provide(LinkRouter, provides=ILinkRouter)
    queries = provide(LinkQueries, provides=ILinkQueries)
    resolution = provide(LinkResolution, provides=ILinkResolution)
    options = provide(FormatOptions, provides=IFormatOptions)
