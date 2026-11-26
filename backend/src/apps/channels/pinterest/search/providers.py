from dishka import Provider, Scope, provide

from src.apps.channels.pinterest.search.app.interfaces.gateway import (
    IPinterestSearchGateway,
)
from src.apps.channels.pinterest.search.app.interfaces.queries import (
    IPinterestSearch,
)
from src.apps.channels.pinterest.search.app.queries.pages import (
    PinterestSearch,
)
from src.apps.channels.pinterest.search.infra.http.client import (
    PinterestSearchGateway,
)


class PinterestSearchProvider(Provider):
    scope = Scope.APP
    gateway = provide(PinterestSearchGateway, provides=IPinterestSearchGateway)
    search = provide(PinterestSearch, provides=IPinterestSearch)
