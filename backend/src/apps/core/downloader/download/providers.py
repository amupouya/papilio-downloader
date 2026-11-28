from dishka import Provider, Scope, collect, provide

from src.apps.core.downloader.download.app.executions.files import (
    DownloadTransfer,
)
from src.apps.core.downloader.download.app.executions.uploads import (
    ReceivedUpload,
)
from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.app.interfaces.formats import (
    IDownloadFormatInspection,
)
from src.apps.core.downloader.download.app.interfaces.handoff import (
    IFileHandoff,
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
from src.apps.core.downloader.download.app.interfaces.uploads import (
    IReceivedUpload,
)
from src.apps.core.downloader.download.app.pipelines.downloads import (
    DownloadPipeline,
)
from src.apps.core.downloader.download.app.queries.formats import (
    DownloadFormatInspectionQuery,
)
from src.apps.core.downloader.download.app.queries.selection import (
    DownloadPreparation,
)
from src.apps.core.downloader.download.infra.broker.handoff import (
    NatsFileHandoff,
)
from src.apps.core.downloader.download.infra.storage.files import (
    DownloadFileStorage,
)


class DownloadProvider(Provider):
    scope = Scope.APP

    sources = collect(IDownloadSource, scope=Scope.APP)
    preparation = provide(DownloadPreparation, provides=IDownloadPreparation)
    format_inspection = provide(
        DownloadFormatInspectionQuery, provides=IDownloadFormatInspection
    )
    storage = provide(DownloadFileStorage, provides=IDownloadFileStorage)
    transfer = provide(DownloadTransfer, provides=IDownloadTransfer)
    download = provide(DownloadPipeline, provides=IDownload)
    handoff = provide(NatsFileHandoff, provides=IFileHandoff)
    uploads = provide(ReceivedUpload, provides=IReceivedUpload)
