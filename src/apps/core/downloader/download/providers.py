from dishka import Provider, Scope, collect, provide

from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.sources import (
    IDownloadSource,
)
from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadFileStorage,
)
from src.apps.core.downloader.download.app.pipelines.storage import (
    DownloadPipeline,
)
from src.apps.core.downloader.download.app.services.preparation import (
    DownloadPreparation,
)
from src.apps.core.downloader.download.infra.storage.files import (
    DownloadFileStorage,
)


class DownloadProvider(Provider):
    scope = Scope.APP

    sources = collect(IDownloadSource, scope=Scope.APP)
    preparation = provide(DownloadPreparation, provides=IDownloadPreparation)
    storage = provide(DownloadFileStorage, provides=IDownloadFileStorage)
    download = provide(DownloadPipeline, provides=IDownload)
