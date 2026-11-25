from dishka import Provider, Scope, provide

from src.apps.channels.x.spaces.app.interfaces.catalogues import (
    ISpaceCatalogue,
)
from src.apps.channels.x.spaces.app.interfaces.queries import IXSpaces
from src.apps.channels.x.spaces.app.queries.media import XSpaces
from src.apps.channels.x.spaces.infra.catalogues.media import SpaceCatalogue


class XSpacesProvider(Provider):
    scope = Scope.APP
    catalogue = provide(SpaceCatalogue, provides=ISpaceCatalogue)
    queries = provide(XSpaces, provides=IXSpaces)
