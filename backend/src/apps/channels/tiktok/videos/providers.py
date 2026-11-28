from dishka import Provider, Scope, provide
from papilio.core.config import Settings
from yarl import URL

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
from src.apps.channels.tiktok.videos.infra.http.playback import TikTokPlayback
from src.apps.channels.tiktok.videos.infra.http.resolver import TikTokResolver
from src.settings.config import DownloaderSettings
from src.shared.infra.http.client import PublicHTTPClient


class TikTokVideosProvider(Provider):
    scope = Scope.APP
    playback = provide(TikTokPlayback)
    catalogue = provide(TikTokCatalogue, provides=ITikTokCatalogue)
    queries = provide(TikTokVideos, provides=ITikTokVideos)

    @provide
    def resolver(
        self, http: PublicHTTPClient, settings: Settings
    ) -> TikTokResolver:
        endpoint = (
            settings.tiktok_resolver_url
            if isinstance(settings, DownloaderSettings)
            else None
        )
        return TikTokResolver(http, URL(str(endpoint)) if endpoint else None)
