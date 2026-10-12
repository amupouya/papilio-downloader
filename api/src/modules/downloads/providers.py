from dishka import Provider, Scope, alias, provide

from src.config.settings import Runtime
from src.modules.billing.interfaces import Quotas
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.jobs import JobService
from src.modules.downloads.app.queries import DownloadQueries
from src.modules.downloads.app.worker import Worker
from src.modules.downloads.infra.mysql import JobRepository
from src.modules.downloads.interfaces import (
    IDownloadCommands,
    IDownloadQueries,
    IDownloadWorker,
    JobData,
    Jobs,
)
from src.modules.downloads.tasks.schedulers import Download, Recover
from src.modules.sources.interfaces import ISourceTransfers


class DownloadProvider(Provider):
    scope = Scope.REQUEST
    repository = provide(JobRepository)
    data_contract = alias(JobRepository, provides=JobData)
    jobs = provide(JobService, provides=Jobs)
    worker = provide(Worker)
    worker_contract = alias(Worker, provides=IDownloadWorker)
    commands_contract = alias(Commands, provides=IDownloadCommands)
    queries = provide(DownloadQueries, provides=IDownloadQueries)
    download = provide(Download)
    recover = provide(Recover)

    @provide
    def commands(
        self,
        jobs: Jobs,
        quotas: Quotas,
        settings: Runtime,
        sources: ISourceTransfers,
    ) -> Commands:
        return Commands(jobs, quotas, settings.max_bytes, sources)
