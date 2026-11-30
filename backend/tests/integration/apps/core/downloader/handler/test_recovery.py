from asyncio import Event, Task, create_task, sleep, timeout, wait_for
from datetime import UTC, datetime, timedelta
from os import environ

import pytest
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import func, insert, select
from sqlmodel import col
from taskiq.receiver import Receiver

from src.apps.core.downloader.download.domain.models.files import (
    DownloadFailed,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
    IDownloadJobLifecycleService,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRecovery,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.models.work import (
    DownloadJobCompletion,
)
from src.apps.core.downloader.handler.infra.broker.tasks import recover_jobs
from src.apps.core.downloader.handler.infra.pg.tables import DownloadJobTable
from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.bootstrap.outbox import pending
from src.bootstrap.scheduler import create_scheduler
from src.settings.config import DownloaderSettings, NatsConfig

pytestmark = pytest.mark.integration


async def test_scheduler_recovers_interrupted_downloads(
    pg: DownloaderSettings,
) -> None:
    server = environ.get("PAPILIO_TEST_NATS_URL")
    if not server:
        pytest.skip(
            "Set PAPILIO_TEST_NATS_URL to an isolated JetStream server"
        )
    pg.nats = NatsConfig(servers=[server])
    broker, beat = create_scheduler(pg)
    broker.is_worker_process = True
    await broker.startup()
    (source,) = beat.sources
    stop = Event()
    listener: Task[None] | None = None
    try:
        container = broker.state.papilio_container
        database = await container.get(DBConnection[PGUnitOfWork])
        async with container() as scope:
            starts = await scope.get(IUserStart)
            owner = await starts.register(
                BotUserStart(telegram_user_id=67533500, first_name="Recovery")
            )
        older, oldest, fresh, stored, ready = range(
            9_000_428_001, 9_000_428_006
        )
        now = datetime.now(UTC)
        async with database.engine.begin() as connection:
            await connection.execute(
                insert(DownloadJobTable),
                [
                    {
                        "id": id,
                        "profile_id": owner.id,
                        "status": status,
                        "source_url": "https://files.example.org/recovery",
                        "updated_at": now - timedelta(seconds=age),
                    }
                    for id, status, age in (
                        (older, DownloadStatus.RUNNING, 3800),
                        (oldest, DownloadStatus.RUNNING, 3900),
                        (fresh, DownloadStatus.RUNNING, 20),
                        (stored, DownloadStatus.STORED, 3900),
                        (ready, DownloadStatus.READY, 3900),
                    )
                ],
            )
            queued = await connection.scalar(
                select(func.count()).select_from(pending)
            )

        async def states() -> dict[int, DownloadStatus]:
            async with database.engine.connect() as connection:
                result = await connection.execute(
                    select(
                        col(DownloadJobTable.id), col(DownloadJobTable.status)
                    ).where(col(DownloadJobTable.profile_id) == owner.id)
                )
                snapshot = dict(result.tuples().all())
            return snapshot

        jobs = await container.get(IDownloadJobLifecycleService)
        assert (
            await jobs.recover_running(
                DownloadRecovery(older_than_seconds=3600, limit=1)
            )
            == 1
        )
        expected = {
            older: DownloadStatus.RUNNING,
            oldest: DownloadStatus.UNKNOWN,
            fresh: DownloadStatus.RUNNING,
            stored: DownloadStatus.STORED,
            ready: DownloadStatus.READY,
        }
        assert await states() == expected

        receiver = Receiver(broker, run_startup=False, max_async_tasks=1)
        listener = create_task(receiver.listen(stop))
        await source.startup()
        try:
            (schedule,) = [
                task
                for task in await source.get_schedules()
                if task.task_name == recover_jobs.name
            ]
            await beat.on_ready(source, schedule)
            expected[older] = DownloadStatus.UNKNOWN
            async with timeout(8):
                while await states() != expected:
                    await sleep(0.05)
        finally:
            await source.shutdown()

        assert await jobs.claim(older) is None
        async with container() as scope:
            admission = await scope.get(IDownloadJobAdmission)
            assert not await admission.enqueue_ready(owner.id, oldest)
            status = await scope.get(IDownloadJobStatus)
            result = await status.find_owned(owner.id, oldest)
            assert result is not None
            assert result.failure == "download_execution_stale"

        completion = DownloadJobCompletion(
            status=DownloadStatus.FAILED,
            items=(DownloadFailed(1, "source_unavailable"),),
            channel=None,
            failure="provider_failure",
            stored_files=0,
            stored_bytes=0,
        )
        assert await jobs.finish(older, completion)
        assert not await jobs.finish(older, completion)
        async with container() as scope:
            status = await scope.get(IDownloadJobStatus)
            result = await status.find_owned(owner.id, older)
            assert result is not None
            assert result.status is DownloadStatus.FAILED
            assert result.items == (
                {"position": 1, "reason": "source_unavailable"},
            )
            assert result.failure == "provider_failure"
        async with database.engine.connect() as connection:
            assert (
                await connection.scalar(
                    select(func.count()).select_from(pending)
                )
                == queued
            )
    finally:
        stop.set()
        try:
            if listener is not None:
                await wait_for(listener, timeout=10)
        finally:
            await broker.shutdown()
