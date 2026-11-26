from dishka import Provider, Scope, collect, provide

from src.apps.core.downloader.download.app.executions.files import (
    DownloadTransfer,
)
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
    IDownloadTransfer,
)
from src.apps.core.downloader.download.app.pipelines.downloads import (
    DownloadPipeline,
)
from src.apps.core.downloader.download.app.queries.selection import (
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
    transfer = provide(DownloadTransfer, provides=IDownloadTransfer)
    download = provide(DownloadPipeline, provides=IDownload)
