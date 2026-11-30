from dishka import Provider, Scope, provide

from src.apps.channels.pinterest.pins.app.interfaces.catalogues import (
    IPinterestPinCatalogue,
)
from src.apps.channels.pinterest.pins.app.interfaces.reads import (
    IPinterestPins,
)
from src.apps.channels.pinterest.pins.app.services.media import PinterestPins
from src.apps.channels.pinterest.pins.infra.catalogues.media import (
    PinterestPinCatalogue,
)


class PinterestPinsProvider(Provider):
    scope = Scope.APP
    catalogue = provide(PinterestPinCatalogue, provides=IPinterestPinCatalogue)
    queries = provide(PinterestPins, provides=IPinterestPins)
