from dishka import Provider, Scope, provide

from src.apps.channels.radiojavan.catalogue.app.interfaces.catalogues import (
    IRadioJavanCatalogue,
)
from src.apps.channels.radiojavan.catalogue.app.interfaces.reads import (
    IRadioJavanRecordings,
)
from src.apps.channels.radiojavan.catalogue.app.services.media import (
    RadioJavanRecordings,
)
from src.apps.channels.radiojavan.catalogue.infra.http.client import (
    RadioJavanCatalogue,
)


class RadioJavanCatalogueProvider(Provider):
    scope = Scope.APP

    recordings = provide(RadioJavanRecordings, provides=IRadioJavanRecordings)
    catalogue = provide(RadioJavanCatalogue, provides=IRadioJavanCatalogue)
