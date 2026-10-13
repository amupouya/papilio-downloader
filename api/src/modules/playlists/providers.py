from dishka import Provider, Scope, provide

from src.modules.playlists.app.playlists import Playlists
from src.modules.playlists.infra.mysql import PlaylistRepository
from src.modules.playlists.interfaces import IPlaylists, PlaylistData


class PlaylistProvider(Provider):
    scope = Scope.REQUEST
    data = provide(PlaylistRepository, provides=PlaylistData)
    playlists = provide(Playlists, provides=IPlaylists)
