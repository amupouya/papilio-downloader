from dishka import Provider, Scope, provide

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
    IDownloadJobLifecycleService,
    IDownloadJobRecords,
    IDownloadJobRegistration,
    IDownloadJobRunner,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.app.interfaces.queue import (
    IDownloadJobQueue,
)
from src.apps.core.downloader.handler.app.pipelines.jobs import (
    DownloadJobRunner,
)
from src.apps.core.downloader.handler.app.services.admissions import (
    DownloadJobAdmission,
)
from src.apps.core.downloader.handler.app.services.jobs import (
    DownloadJobReaderService,
)
from src.apps.core.downloader.handler.app.services.lifecycle import (
    DownloadJobLifecycleService,
)
from src.apps.core.downloader.handler.app.services.registration import (
    DownloadJobRegistration,
)
from src.apps.core.downloader.handler.infra.broker.queue import (
    NatsDownloadQueue,
)
from src.apps.core.downloader.handler.infra.pg.repositories.jobs import (
    DownloadJobRepository,
)


class DownloadHandlerProvider(Provider):
    scope = Scope.APP

    queue = provide(NatsDownloadQueue, provides=IDownloadJobQueue)
    registration = provide(
        DownloadJobRegistration,
        provides=IDownloadJobRegistration,
        scope=Scope.REQUEST,
    )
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
    jobs = provide(
        DownloadJobLifecycleService, provides=IDownloadJobLifecycleService
    )
    status = provide(
        DownloadJobReaderService,
        provides=IDownloadJobStatus,
        scope=Scope.REQUEST,
    )
    runner = provide(DownloadJobRunner, provides=IDownloadJobRunner)
