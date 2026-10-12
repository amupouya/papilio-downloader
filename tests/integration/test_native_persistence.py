"""Real MySQL verification of Papilio scopes and transaction boundaries."""

import asyncio
import hashlib
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
import pytest_asyncio
from dishka import make_async_container
from papilio.core.bootstrap import Bootstrapper
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.db.uow import MySQLUnitOfWork
from sqlalchemy import delete, select, update
from sqlmodel import SQLModel, col

from downloader_contracts.api import DeliveryResult, TransferProgress
from src.config.providers import task_providers
from src.config.settings import Runtime, load_settings
from src.modules.billing.domain.errors import QuotaExceeded
from src.modules.billing.infra.tables import QuotaBucketTable
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.app.commands import DeliveryCommands
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.queries import job_view
from src.modules.downloads.app.worker import Worker
from src.modules.downloads.domain.records import Rejected
from src.modules.downloads.infra.mysql import JobRepository
from src.modules.downloads.infra.tables import DownloadJobTable
from src.modules.downloads.interfaces import IDownloadQueries, Jobs
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.infra.direct import DirectTransfer
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.interfaces import ISourceTransfers
from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.infra.files import LocalArtifacts

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def container():
    dsn = os.getenv("PD_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set PD_TEST_DATABASE_URL for an isolated MySQL database")
    if not dsn.startswith("mysql+aiomysql://") or not dsn.endswith(
        "/downloader_test"
    ):
        raise ValueError(
            "Integration tests require the isolated downloader_test database"
        )
    settings = load_settings()
    assert settings.db is not None
    settings = settings.model_copy(
        update={
            "db": settings.db.model_copy(update={"dsn": dsn}),
        }
    )
    Bootstrapper(settings.app.modules).boot_sqlmodels()
    result = make_async_container(*task_providers(settings))
    try:
        connection = await result.get(DBConnection[MySQLUnitOfWork])
        async with connection.uow() as unit:
            async with unit.transaction():
                for table in reversed(SQLModel.metadata.sorted_tables):
                    await unit.execute(delete(table))
        yield result
    finally:
        await result.close()


async def admit(container, key="update:1", owner=123):
    async with container() as request:
        commands = await request.get(Commands)
        return await commands.admit(owner, key, "https://example.com/file.zip")


async def usage(container, owner=123):
    async with container() as request:
        return await (await request.get(Quotas)).usage(owner)


async def test_duplicate_concurrent_admission_reserves_once(container):
    first, second = await asyncio.gather(admit(container), admit(container))
    assert first.id == second.id
    assert (await usage(container))["reserved"] == 20_000_000
    async with container() as request:
        jobs = await request.get(Jobs)
        unit = await request.get(MySQLUnitOfWork)
        repository = await request.get(JobRepository)
        assert repository.uow is unit
        assert len(await jobs.by_owner(123)) == 1


async def test_progress_survives_new_scope_and_cannot_cross_owners(container):
    async with container() as request:
        commands = await request.get(Commands)
        job = await commands.admit(
            123, "update:progress", "https://example.com/movie.mp4", 321
        )
        duplicate = await commands.admit(
            123, "update:progress", "https://example.com/movie.mp4", 999
        )
        assert duplicate.status_message_id == 321
        jobs = await request.get(Jobs)
        assert await jobs.claim(job.id, "current")
        snapshot = TransferProgress(
            bytes=150,
            percent=15,
            basis="bytes",
            completed_items=1,
            total_items=10,
            title="Ten videos",
        )
        assert await jobs.progress(job.id, "current", 150, snapshot)
        assert not await jobs.progress(job.id, "obsolete", 1)
    async with container() as request:
        queries = await request.get(IDownloadQueries)
        restored = job_view(await queries.get(123, job.id))
        assert restored.status_message_id == 321
        assert restored.filename == "Ten videos"
        assert restored.progress.percent == 15
        assert restored.progress.completed_items == 1
        assert restored.progress.total_items == 10
        with pytest.raises(Rejected, match="not_found"):
            await queries.get(456, job.id)
    assert (await usage(container))["consumed"] == 0


async def test_history_pages_keep_all_owned_jobs(container):
    ids = set()
    for index in range(12):
        job = await admit(container, key=f"page:{index}")
        ids.add(job.id)
        async with container() as request:
            await (await request.get(Commands)).cancel(123, job.id)
    await admit(container, key="other-owner", owner=456)
    async with container() as request:
        queries = await request.get(IDownloadQueries)
        first = await queries.page(123, 0)
        second = await queries.page(123, 10)
        assert len(first.items) == 10 and first.has_more
        assert len(second.items) == 2 and not second.has_more
        assert {str(item.id) for item in first.items + second.items} == ids


async def test_reservation_and_job_roll_back_together(container):
    class InterruptedAdmission(Commands):
        @transactional
        async def admit(self, owner, key, url):
            await super().admit(owner, key, url)
            raise RuntimeError("Simulated crash before outer commit")

    async with container() as request:
        commands = InterruptedAdmission(
            await request.get(Jobs),
            await request.get(Quotas),
            20_000_000,
            await request.get(ISourceTransfers),
        )
        with pytest.raises(RuntimeError):
            await commands.admit(
                123, "update:1", "https://example.com/file.zip"
            )
    assert (await usage(container))["reserved"] == 0
    async with container() as request:
        assert await (await request.get(Jobs)).by_owner(123) == []


async def test_quota_race_cannot_overdraw(container):
    await usage(container)
    async with container() as request:
        unit = await request.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(
                update(QuotaBucketTable).values(limit_bytes=300)
            )

    async def reserve():
        async with container() as request:
            try:
                await (await request.get(Quotas)).reserve(
                    str(uuid4()), 123, 200
                )
                return True
            except QuotaExceeded:
                return False

    assert sorted(await asyncio.gather(reserve(), reserve())) == [False, True]
    assert (await usage(container))["reserved"] == 200


async def test_cancel_is_owner_checked_and_releases_once(container):
    job = await admit(container)
    async with container() as request:
        with pytest.raises(Rejected, match="not_found"):
            await (await request.get(Commands)).cancel(456, job.id)
    assert (await usage(container))["reserved"] == 20_000_000
    async with container() as request:
        await (await request.get(Commands)).cancel(123, job.id)
    assert (await usage(container))["reserved"] == 0
    async with container() as request:
        with pytest.raises(Rejected, match="cannot_cancel"):
            await (await request.get(Commands)).cancel(123, job.id)
    assert (await usage(container))["consumed"] == 0


async def test_stale_worker_is_fenced_after_recovery(container):
    job = await admit(container)
    async with container() as request:
        worker = await request.get(Worker)
        await worker._claim(job.id, "old")
        unit = await request.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(
                update(DownloadJobTable)
                .where(
                    col(DownloadJobTable.id) == job.id,
                )
                .values(
                    lease_until=datetime.now(timezone.utc).replace(tzinfo=None)
                    - timedelta(seconds=1)
                )
            )
        assert job.id in await worker.pending()
        await worker._claim(job.id, "new")
        assert not await worker._progress(job.id, "old", 10)
        assert await worker._progress(job.id, "new", 10)


class ControlledTransfer:
    def __init__(self, root):
        self.root = root

    async def download(self, id, token, url, progress):
        assert not MySQLUnitOfWork.current().in_transaction
        assert await progress(17)
        content = b"complete-file-17b"
        assert len(content) == 17
        (self.root / f"{id}-{token}.dat").write_bytes(content)
        (self.root / f"{id}-{token}.sha256").write_text(
            hashlib.sha256(content).hexdigest()
        )
        return 17, "file.zip"


class ControlledDelivery:
    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = 0

    async def send(self, job):
        assert not MySQLUnitOfWork.current().in_transaction
        self.calls += 1
        return DeliveryResult(
            outcome="sent"
            if self.outcome == "sent_without_receipt"
            else self.outcome,
            message_id=42 if self.outcome == "sent" else None,
        )

    async def notice(self, request):
        assert not MySQLUnitOfWork.current().in_transaction


@pytest.mark.parametrize(
    "outcome", ["sent", "unknown", "rejected", "sent_without_receipt"]
)
async def test_delivery_receipt_and_unknown_accounting(
    container, outcome, tmp_path
):
    job = await admit(container)
    delivery = ControlledDelivery(outcome)
    transfer = ControlledTransfer(tmp_path)
    artifacts = ArtifactCleanup(
        LocalArtifacts(Runtime(service_key="x" * 32, artifact_root=tmp_path))
    )
    async with container() as request:
        worker = Worker(
            await request.get(Jobs),
            await request.get(Quotas),
            SourceTransfers(transfer, transfer),
            DeliveryCommands(delivery),
            artifacts,
        )
        await worker.process(job.id)
        await worker.process(job.id)
    assert delivery.calls == 1
    consumed = 17 if outcome == "sent" else 0
    ambiguous = outcome in {"unknown", "sent_without_receipt"}
    held = 20_000_000 if ambiguous else 0
    assert (await usage(container))["consumed"] == consumed
    assert (await usage(container))["reserved"] == held
    assert bool(list(tmp_path.iterdir())) == ambiguous
    async with container() as request:
        jobs = await request.get(Jobs)
        persisted = await jobs.get(job.id)
        assert persisted is not None
        expected = (
            "delivery_unknown"
            if ambiguous
            else "completed"
            if outcome == "sent"
            else "failed"
        )
        assert persisted.status == expected


async def test_nested_quota_failure_rolls_back_admission(container):
    await usage(container)
    async with container() as request:
        unit = await request.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(update(QuotaBucketTable).values(limit_bytes=10))
    with pytest.raises(Rejected, match="quota_exceeded"):
        await admit(container)
    async with container() as request:
        jobs = await request.get(Jobs)
        assert await jobs.by_owner(123) == []
        unit = await request.get(MySQLUnitOfWork)
        bucket = (await unit.execute(select(QuotaBucketTable))).scalar_one()
        assert bucket.reserved == 0


async def test_extractor_progress_uses_the_request_database_on_its_loop(
    container, tmp_path, monkeypatch
):
    spawn = subprocess.Popen

    def unavailable(args, **kwargs):
        assert "PD_DATABASE_URL" not in kwargs["env"]
        return spawn(
            [
                sys.executable,
                "-c",
                'print(\'{"error":"source_unavailable"}\')',
            ],
            **kwargs,
        )

    monkeypatch.setattr(subprocess, "Popen", unavailable)
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    async with container() as request:
        commands = await request.get(Commands)
        job = await commands.admit(
            123,
            "extractor:failure",
            "https://www.youtube.com/watch?v=jNQXAC9IVRw",
        )
        worker = Worker(
            await request.get(Jobs),
            await request.get(Quotas),
            SourceTransfers(DirectTransfer(config), ExtractorProcess(config)),
            DeliveryCommands(ControlledDelivery("sent")),
            ArtifactCleanup(LocalArtifacts(config)),
        )
        await worker.process(job.id)
    async with container() as request:
        jobs = await request.get(Jobs)
        persisted = await jobs.get(job.id)
        assert persisted is not None
        assert persisted.status == "failed"
        assert persisted.error == "source_unavailable"
    quota = await usage(container)
    assert quota["reserved"] == quota["consumed"] == 0
    assert not list(tmp_path.iterdir())
