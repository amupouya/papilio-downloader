from dishka import Provider, Scope, provide

from src.apps.channels.youtube.search.app.interfaces.gateways import (
    IYouTubeSearchGateway,
)
from src.apps.channels.youtube.search.app.interfaces.reads import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.app.services.search import (
    YouTubeSearchService,
)
from src.apps.channels.youtube.search.infra.http.client import (
    YouTubeSearchGateway,
)


class YouTubeSearchProvider(Provider):
    scope = Scope.APP

    gateway = provide(YouTubeSearchGateway, provides=IYouTubeSearchGateway)
    search = provide(YouTubeSearchService, provides=IYouTubeSearch)
