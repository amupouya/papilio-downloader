from dishka import Provider, Scope, provide

from src.apps.channels.tiktok.videos.app.interfaces.catalogues import (
    ITikTokCatalogue,
)
from src.apps.channels.tiktok.videos.app.interfaces.queries import (
    ITikTokVideos,
)
from src.apps.channels.tiktok.videos.app.queries.media import TikTokVideos
from src.apps.channels.tiktok.videos.infra.catalogues.media import (
    TikTokCatalogue,
)


class TikTokVideosProvider(Provider):
    scope = Scope.APP
    catalogue = provide(TikTokCatalogue, provides=ITikTokCatalogue)
    queries = provide(TikTokVideos, provides=ITikTokVideos)
