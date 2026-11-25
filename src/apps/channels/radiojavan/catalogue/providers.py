from dishka import Provider, Scope, provide

from src.apps.channels.radiojavan.catalogue.app.interfaces.catalogues import (
    IRadioJavanCatalogue,
)
from src.apps.channels.radiojavan.catalogue.app.interfaces.queries import (
    IRadioJavan,
)
from src.apps.channels.radiojavan.catalogue.app.queries.media import RadioJavan
from src.apps.channels.radiojavan.catalogue.infra.http.client import (
    RadioJavanCatalogue,
)


class RadioJavanCatalogueProvider(Provider):
    scope = Scope.APP

    catalogue = provide(RadioJavanCatalogue, provides=IRadioJavanCatalogue)
    queries = provide(RadioJavan, provides=IRadioJavan)
