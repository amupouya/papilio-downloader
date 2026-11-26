from dishka import Provider, Scope, provide

from src.apps.channels.radiojavan.playlists.app.interfaces.catalogues import (
    IRadioJavanPlaylistCatalogue,
)
from src.apps.channels.radiojavan.playlists.app.interfaces.queries import (
    IRadioJavanPlaylists,
)
from src.apps.channels.radiojavan.playlists.app.queries.members import (
    RadioJavanPlaylists,
)
from src.apps.channels.radiojavan.playlists.infra.http.client import (
    RadioJavanPlaylistCatalogue,
)


class RadioJavanPlaylistsProvider(Provider):
    catalogue = provide(
        RadioJavanPlaylistCatalogue,
        provides=IRadioJavanPlaylistCatalogue,
        scope=Scope.APP,
    )
    queries = provide(
        RadioJavanPlaylists, provides=IRadioJavanPlaylists, scope=Scope.APP
    )
