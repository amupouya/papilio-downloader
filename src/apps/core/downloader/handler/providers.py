from dishka import Provider, Scope, alias, provide

from src.apps.core.downloader.handler.app.executions.jobs import (
    DownloadJobExecution,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadHandler,
    IDownloadJobExecution,
    IDownloadJobRecords,
    IDownloadJobRunner,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.app.pipelines.admission import (
    DownloadHandler,
)
from src.apps.core.downloader.handler.app.pipelines.execution import (
    DownloadJobRunner,
)
from src.apps.core.downloader.handler.infra.pg.repositories.jobs import (
    DownloadJobRepository,
)


class DownloadHandlerProvider(Provider):
    scope = Scope.APP

    records = provide(
        DownloadJobRepository,
        provides=IDownloadJobRecords,
        scope=Scope.REQUEST,
    )
    jobs = provide(DownloadJobExecution, provides=IDownloadJobExecution)
    status = alias(IDownloadJobExecution, provides=IDownloadJobStatus)
    handler = provide(DownloadHandler, provides=IDownloadHandler)
    runner = provide(DownloadJobRunner, provides=IDownloadJobRunner)
