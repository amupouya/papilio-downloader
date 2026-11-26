from dishka import Provider, Scope, provide

from src.apps.channels.pinterest.pins.app.interfaces.catalogues import (
    IPinterestPinCatalogue,
)
from src.apps.channels.pinterest.pins.app.interfaces.queries import (
    IPinterestPins,
)
from src.apps.channels.pinterest.pins.app.queries.media import PinterestPins
from src.apps.channels.pinterest.pins.infra.catalogues.media import (
    PinterestPinCatalogue,
)


class PinterestPinsProvider(Provider):
    scope = Scope.APP
    catalogue = provide(PinterestPinCatalogue, provides=IPinterestPinCatalogue)
    queries = provide(PinterestPins, provides=IPinterestPins)
