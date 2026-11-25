from dishka import Provider, Scope, provide

from src.apps.channels.radiojavan.playlists.app.interfaces.queries import (
    IRadioJavanPlaylists,
)
from src.apps.channels.radiojavan.playlists.app.queries.members import (
    RadioJavanPlaylists,
)


class RadioJavanPlaylistsProvider(Provider):
    queries = provide(
        RadioJavanPlaylists, provides=IRadioJavanPlaylists, scope=Scope.APP
    )
