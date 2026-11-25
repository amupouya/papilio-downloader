from dishka import Provider, Scope, provide

from src.apps.channels.instagram.catalogue.infra.catalogues.media import (
    InstagramCatalogue,
)
from src.apps.channels.instagram.catalogue.interfaces import (
    IInstagramCatalogue,
)


class InstagramCatalogueProvider(Provider):
    catalogue = provide(
        InstagramCatalogue, provides=IInstagramCatalogue, scope=Scope.APP
    )
