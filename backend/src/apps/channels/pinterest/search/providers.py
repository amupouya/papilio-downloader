from dishka import Provider, Scope, provide

from src.apps.channels.pinterest.search.app.interfaces.gateway import (
    IPinterestSearchGateway,
)
from src.apps.channels.pinterest.search.app.interfaces.reads import (
    IPinterestSearch,
)
from src.apps.channels.pinterest.search.app.services.search import (
    PinterestSearchService,
)
from src.apps.channels.pinterest.search.infra.http.client import (
    PinterestSearchGateway,
)


class PinterestSearchProvider(Provider):
    scope = Scope.APP
    gateway = provide(PinterestSearchGateway, provides=IPinterestSearchGateway)
    search = provide(PinterestSearchService, provides=IPinterestSearch)
