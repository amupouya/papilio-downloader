from dishka import Provider, Scope, provide

from src.config.settings import Runtime
from src.modules.billing.interfaces import Quotas
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.worker import Worker
from src.modules.downloads.infra.mysql import JobRepository
from src.modules.downloads.interfaces import Jobs
from src.modules.downloads.tasks.schedulers import Download, Recover


class DownloadProvider(Provider):
    scope = Scope.REQUEST
    jobs = provide(JobRepository, provides=Jobs)
    worker = provide(Worker)
    download = provide(Download)
    recover = provide(Recover)

    @provide
    def commands(
        self, jobs: Jobs, quotas: Quotas, settings: Runtime
    ) -> Commands:
        return Commands(jobs, quotas, settings.max_bytes)
