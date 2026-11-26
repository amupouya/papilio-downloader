from dishka import Provider, Scope, provide

from src.apps.core.downloader.handler.app.commands.admissions import (
    DownloadJobAdmission,
)
from src.apps.core.downloader.handler.app.executions.jobs import (
    DownloadJobExecution,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadHandler,
    IDownloadJobAdmission,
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
from src.apps.core.downloader.handler.app.queries.jobs import (
    DownloadJobQueries,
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
    admission = provide(
        DownloadJobAdmission,
        provides=IDownloadJobAdmission,
        scope=Scope.REQUEST,
    )
    jobs = provide(DownloadJobExecution, provides=IDownloadJobExecution)
    status = provide(
        DownloadJobQueries, provides=IDownloadJobStatus, scope=Scope.REQUEST
    )
    handler = provide(
        DownloadHandler, provides=IDownloadHandler, scope=Scope.REQUEST
    )
    runner = provide(DownloadJobRunner, provides=IDownloadJobRunner)
