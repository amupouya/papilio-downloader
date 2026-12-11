from dishka import FromDishka
from papilio_tasks.apps.events.routers.nats import NatsRouter
from papilio_tasks.apps.schedulers import Task, TaskRouter

from src.downloads.events import DownloadReady
from src.downloads.inputs import DownloadRecovery
from src.downloads.interfaces import (
    IDownloadJobLifecycleService,
    IDownloadJobRunner,
)
from src.downloads.publishers import download_ready
from src.downloads.queue_config import BrokerConfig

recover_jobs = Task[[DownloadRecovery], int](name="downloader.jobs.recover.v1")


schedule_router = TaskRouter()


@schedule_router.task(recover_jobs, schedule=BrokerConfig.recovery_schedule)
async def recover(
    query: DownloadRecovery, *, jobs: FromDishka[IDownloadJobLifecycleService]
) -> int:
    """Record one bounded batch of unconfirmed download outcomes."""
    count = await jobs.recover_running(query)
    return count


event_router = NatsRouter()


@event_router.subscriber(
    publisher=download_ready,
    durable=BrokerConfig.durable,
    pull_sub=True,
)
async def store_download(
    event: DownloadReady, *, runner: FromDishka[IDownloadJobRunner]
) -> None:
    """Run the committed download identified by a JetStream event."""
    await runner.run(event.download_id)
