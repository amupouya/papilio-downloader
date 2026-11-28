from dishka import Provider, Scope, provide

from src.apps.channels.youtube.playlists.app.interfaces.catalogues import (
    IYouTubePlaylists,
)
from src.apps.channels.youtube.playlists.infra.catalogues.videos import (
    YouTubePlaylistCatalogue,
)


class YouTubePlaylistProvider(Provider):
    scope = Scope.APP
    catalogue = provide(YouTubePlaylistCatalogue, provides=IYouTubePlaylists)
