from dishka import Provider, Scope, provide

from src.modules.playlists.app.playlists import Playlists
from src.modules.playlists.app.sharing import IPlaylistSharing, PlaylistSharing
from src.modules.playlists.infra.mysql import PlaylistRepository
from src.modules.playlists.infra.shares import ShareRepository
from src.modules.playlists.interfaces import (
    IPlaylists,
    PlaylistData,
    PlaylistShareData,
)


class PlaylistProvider(Provider):
    scope = Scope.REQUEST
    data = provide(PlaylistRepository, provides=PlaylistData)

    playlists = provide(Playlists, provides=IPlaylists)

    share_repository = provide(ShareRepository, provides=PlaylistShareData)
    sharing = provide(PlaylistSharing, provides=IPlaylistSharing)
