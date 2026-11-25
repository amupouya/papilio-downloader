from dishka import Provider, Scope, provide

from src.apps.channels.spotify.catalogue.app.interfaces.downloads import (
    ISpotifyDownloads,
)
from src.apps.channels.spotify.catalogue.app.interfaces.gateway import (
    ISpotifyGateway,
)
from src.apps.channels.spotify.catalogue.app.interfaces.queries import (
    ISpotifyCatalogue,
)
from src.apps.channels.spotify.catalogue.app.queries.downloads import (
    SpotifyDownloads,
)
from src.apps.channels.spotify.catalogue.app.queries.records import (
    SpotifyCatalogue,
)
from src.apps.channels.spotify.catalogue.infra.http.client import (
    SpotifyGateway,
)


class SpotifyCatalogueProvider(Provider):
    scope = Scope.APP
    gateway = provide(SpotifyGateway, provides=ISpotifyGateway)
    catalogue = provide(SpotifyCatalogue, provides=ISpotifyCatalogue)
    downloads = provide(SpotifyDownloads, provides=ISpotifyDownloads)
