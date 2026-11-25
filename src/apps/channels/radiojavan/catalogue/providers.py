from dishka import Provider, Scope, provide

from src.apps.channels.radiojavan.catalogue.app.interfaces.catalogues import (
    IRadioJavanCatalogue,
)
from src.apps.channels.radiojavan.catalogue.app.interfaces.queries import (
    IRadioJavanRecordings,
)
from src.apps.channels.radiojavan.catalogue.app.queries.media import (
    RadioJavanRecordings,
)
from src.apps.channels.radiojavan.catalogue.infra.http.client import (
    RadioJavanCatalogue,
)


class RadioJavanCatalogueProvider(Provider):
    scope = Scope.APP

    recordings = provide(RadioJavanRecordings, provides=IRadioJavanRecordings)
    catalogue = provide(RadioJavanCatalogue, provides=IRadioJavanCatalogue)
