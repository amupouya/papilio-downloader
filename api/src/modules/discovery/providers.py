from dishka import Provider, Scope, provide

from src.modules.discovery.app.discovery import Discovery
from src.modules.discovery.infra.mysql import SearchPageRepository
from src.modules.discovery.interfaces import IDiscovery, SearchPages


class DiscoveryProvider(Provider):
    scope = Scope.REQUEST
    pages = provide(SearchPageRepository, provides=SearchPages)
    discovery = provide(Discovery, provides=IDiscovery)
