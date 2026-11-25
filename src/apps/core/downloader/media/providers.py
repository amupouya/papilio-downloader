from dishka import Provider, Scope, provide

from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDirectMedia,
    IDownloaderMedia,
)
from src.apps.core.downloader.media.app.pipelines.downloads import (
    DownloaderMedia,
)
from src.apps.core.downloader.media.infra.http.transfers import MediaTransfer


class DownloaderMediaProvider(Provider):
    scope = Scope.APP

    direct = provide(MediaTransfer, provides=IDirectMedia)
    transfer = provide(DownloaderMedia, provides=IDownloaderMedia)
