from dishka import Provider, Scope, provide

from src.apps.channels.tiktok.photos.app.interfaces.reads import ITikTokPhotos
from src.apps.channels.tiktok.photos.infra.catalogues.media import (
    TikTokPhotoCatalogue,
)


class TikTokPhotosProvider(Provider):
    scope = Scope.APP
    catalogue = provide(TikTokPhotoCatalogue, provides=ITikTokPhotos)
