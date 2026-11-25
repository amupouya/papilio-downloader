from dishka import Provider, Scope, collect, provide

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.sources import (
    IDownloadSource,
)
from src.apps.core.downloader.download.app.services.preparation import (
    DownloadPreparation,
)


class DownloadProvider(Provider):
    scope = Scope.APP

    sources = collect(IDownloadSource, scope=Scope.APP)
    preparation = provide(DownloadPreparation, provides=IDownloadPreparation)
