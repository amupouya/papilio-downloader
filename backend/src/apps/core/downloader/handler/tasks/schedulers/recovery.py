from dishka import FromDishka
from papilio_tasks.apps.schedulers import TaskRouter

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobLifecycleService,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRecovery,
)
from src.apps.core.downloader.handler.infra.broker.config import BrokerConfig
from src.apps.core.downloader.handler.infra.broker.tasks import recover_jobs

router = TaskRouter()


@router.task(recover_jobs, schedule=BrokerConfig.recovery_schedule)
async def recover(
    query: DownloadRecovery, *, jobs: FromDishka[IDownloadJobLifecycleService]
) -> int:
    """Record one bounded batch of unconfirmed download outcomes."""
    count = await jobs.recover_running(query)
    return count
