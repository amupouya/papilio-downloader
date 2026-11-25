from dishka import Provider, Scope, provide

from src.apps.channels.instagram.catalogue.app.interfaces.catalogues import (
    IInstagramCatalogue,
)
from src.apps.channels.instagram.catalogue.infra.catalogues.media import (
    InstagramCatalogue,
)


class InstagramCatalogueProvider(Provider):
    catalogue = provide(
        InstagramCatalogue, provides=IInstagramCatalogue, scope=Scope.APP
    )
