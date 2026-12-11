from dishka import Provider, Scope, provide

from src.downloads.history import DownloadJobReaderService
from src.downloads.interfaces import (
    IDownloadJobAdmission,
    IDownloadJobLifecycleService,
    IDownloadJobQueue,
    IDownloadJobRecords,
    IDownloadJobRegistration,
    IDownloadJobRunner,
    IDownloadJobStatus,
)
from src.downloads.postgres import DownloadJobRepository
from src.downloads.queue import NatsDownloadQueue
from src.downloads.registration import DownloadJobRegistration
from src.downloads.run import DownloadJobRunner
from src.downloads.state import DownloadJobLifecycleService
from src.downloads.submit import DownloadJobAdmission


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
