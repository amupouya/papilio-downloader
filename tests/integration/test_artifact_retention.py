"""Archive policy through native transactions, workers and recovery."""

import asyncio
import hashlib
import os
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from papilio.infra.db.uow import MySQLUnitOfWork

from downloader_contracts.api import DeliveryResult
from src.config.settings import Runtime
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.dispatch import DownloadDelivery
from src.modules.downloads.app.worker import Worker
from src.modules.downloads.interfaces import Jobs
from src.modules.messaging.outbox.public import IOutbox
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import ExtractionRequired
from src.modules.storage.domain.collections import ArchiveReceipt, StoredObject
from src.modules.storage.domain.messages import archive_message
from src.modules.storage.domain.retention import ArtifactDisposition
from src.modules.storage.interfaces import (
    ArtifactFiles,
    IArtifactActivity,
    IArtifactArchive,
    IArtifactCleanup,
    IArtifactRetention,
)
from src.modules.storage.tasks.schedulers import (
    ArchiveAttemptTask,
    ArchiveOldAttempts,
)
from tests.integration.test_delivery_pipeline import SourceEngineDouble

pytestmark = pytest.mark.integration
KNOWN = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
UNKNOWN = "https://short.example/abc#video"


async def setup(container, tmp_path, url=UNKNOWN):
    async with container() as scope:
        config = await scope.get(Runtime)
        config.artifact_root = tmp_path
        job = await (await scope.get(Commands)).admit(123, "retention", url)
    return job


def objects():
    def persist(attempt):
        assert not MySQLUnitOfWork.current().in_transaction
        data = b"controlled-external-source-video"
        return ArchiveReceipt(
            attempt.id,
            attempt.token,
            (
                StoredObject(
                    "controlled-key",
                    hashlib.sha256(data).hexdigest(),
                    len(data),
                ),
            ),
        )

    return SimpleNamespace(
        enabled=True, persist=Mock(side_effect=persist), verify=Mock()
    )


@pytest.mark.parametrize("pipeline", [False, True])
@pytest.mark.parametrize("url", [UNKNOWN, KNOWN])
@pytest.mark.parametrize("outcome", ["sent", "unknown"])
async def test_delivery_retains_known_archive_and_preserves_unknown_sends(
    container, tmp_path, pipeline, url, outcome
):
    job = await setup(container, tmp_path, url)
    backend = objects()
    source = SourceEngineDouble(tmp_path)
    token = str(uuid4())
    async with container() as scope:
        archive = await scope.get(IArtifactArchive)
        archive.objects = backend
        worker = await scope.get(Worker)
        worker.transfer.direct = SimpleNamespace(
            download=AsyncMock(side_effect=ExtractionRequired(url))
        )
        worker.transfer.extractor = source
        worker.delivery.gateway = SimpleNamespace(
            send=AsyncMock(
                return_value=DeliveryResult(
                    outcome=outcome,
                    message_id=99 if outcome == "sent" else None,
                )
            ),
            notice=AsyncMock(),
        )
        event = await worker.process(job.id, token, queued_delivery=pipeline)
        if pipeline:
            assert event is not None
            dispatcher = await scope.get(DownloadDelivery)
            await dispatcher.dispatch(event, str(uuid4()))
        row = await (await scope.get(Jobs)).get(job.id)
        assert row.status == (
            "completed" if outcome == "sent" else "delivery_unknown"
        )
        message = await (await scope.get(IOutbox)).get(token)
        path = tmp_path / f"{job.id}-{token}.dat"
        if outcome == "unknown":
            assert message is None and path.exists()
            assert (
                await (await scope.get(IArtifactRetention)).disposition(
                    job.id, token
                )
                == ArtifactDisposition.RETAIN
            )
        elif url == UNKNOWN:
            assert message is None and not path.exists()
            assert not path.with_suffix(".sha256").exists()
            # An old envelope must be harmless after immediate cleanup.
            assert await archive.persist(token) is None
        else:
            assert message is not None and path.exists()
            await (await scope.get(ArchiveAttemptTask)).run(message.id)
            assert not path.exists()
            assert backend.persist.call_count == 1
            # A committed manifest can recover without an intact local copy.
            target = tmp_path / "preserve-target"
            target.write_bytes(b"unrelated")
            path.symlink_to(target)
            receipt = await archive.persist(token)
            assert receipt is not None and receipt.token == token
            assert backend.persist.call_count == 1
            backend.verify.assert_called_once_with(receipt)
            assert target.read_bytes() == b"unrelated"
        if url == UNKNOWN or outcome == "unknown":
            backend.persist.assert_not_called()
            backend.verify.assert_not_called()


@pytest.mark.parametrize(
    "outcome", ["completed", "delivery_unknown", "failed"]
)
async def test_recovery_cannot_archive_unknown_source_or_delete_unknown_send(
    container, tmp_path, outcome
):
    job = await setup(container, tmp_path)
    token = str(uuid4())
    path = tmp_path / f"{job.id}-{token}.dat"
    path.write_bytes(b"controlled-external-source-video")
    os.utime(path, (time.time() - 601,) * 2)
    backend = objects()
    async with container() as scope:
        jobs = await scope.get(Jobs)
        assert await jobs.claim(job.id, token) is not None
        assert await jobs.delivering(
            job.id, token, path.stat().st_size, "video.mp4"
        )
        assert await jobs.finish(
            job.id,
            token,
            outcome,
            None,
            receipt=99 if outcome == "completed" else None,
        )
        archive = await scope.get(IArtifactArchive)
        archive.objects = backend
        outbox = await scope.get(IOutbox)
        await (await scope.get(ArchiveOldAttempts)).run()
        message = await outbox.get(token)
        if outcome == "delivery_unknown":
            assert message is None and path.exists()
            # Even a legacy pre-staged archive intent cannot remove this file.
            message = archive_message(job.id, token)
            await outbox.add((message,))
            with pytest.raises(ValueError, match="artifact_not_terminal"):
                await (await scope.get(ArchiveAttemptTask)).run(message.id)
            assert path.exists()
        else:
            assert message is not None
            await (await scope.get(ArchiveAttemptTask)).run(message.id)
            assert not path.exists()
            # A crash between local removal and inbox acknowledgement must
            # not turn a harmless retry into a permanent missing-file error.
            assert await archive.persist(token) is None
        backend.persist.assert_not_called()
        backend.verify.assert_not_called()


async def test_stale_attempt_cannot_archive_new_attempt(container, tmp_path):
    job = await setup(container, tmp_path, KNOWN)
    token, stale = str(uuid4()), str(uuid4())
    async with container() as scope:
        jobs = await scope.get(Jobs)
        assert await jobs.claim(job.id, token) is not None
        policy = await scope.get(IArtifactRetention)
        assert (
            await policy.disposition(job.id, token)
            == ArtifactDisposition.RETAIN
        )
        assert (
            await policy.disposition(job.id, stale)
            == ArtifactDisposition.REMOVE
        )


async def test_missing_known_artifact_still_fails_integrity(
    container, tmp_path
):
    job = await setup(container, tmp_path, KNOWN)
    token = str(uuid4())
    backend = objects()
    async with container() as scope:
        jobs = await scope.get(Jobs)
        assert await jobs.claim(job.id, token) is not None
        assert await jobs.delivering(job.id, token, 30, "video.mp4")
        assert await jobs.finish(job.id, token, "completed", None, receipt=99)
        archive = await scope.get(IArtifactArchive)
        archive.objects = backend
        with pytest.raises(ValueError, match="incomplete_file"):
            await archive.persist(token)
        backend.persist.assert_not_called()


@pytest.mark.parametrize("outcome", ["sent", "unknown"])
async def test_real_worker_and_dispatch_protect_files_against_stale_sweep(
    container, tmp_path, outcome
):
    job = await setup(container, tmp_path)
    token = str(uuid4())
    path = tmp_path / f"{job.id}-{token}.dat"
    data = b"controlled complete source"
    async with container() as scope:
        files = await scope.get(ArtifactFiles)
        assert await scope.get(IArtifactActivity) is files
        worker = await scope.get(Worker)

        async def download(*args, **options):
            path.write_bytes(data)
            path.with_suffix(".sha256").write_text(
                hashlib.sha256(data).hexdigest()
            )
            for artifact in (path, path.with_suffix(".sha256")):
                os.utime(artifact, (time.time() - 601,) * 2)
            # Check the real worker lease without DB protection masking it.
            assert await asyncio.to_thread(files.sweep, ()) == 0
            return SourceFile(len(data), "video.mp4")

        async def send(request):
            assert await asyncio.to_thread(files.sweep, ()) == 0
            assert path.read_bytes() == data
            return DeliveryResult(
                outcome=outcome, message_id=99 if outcome == "sent" else None
            )

        worker.transfer = SimpleNamespace(download=download)
        worker.delivery.gateway = SimpleNamespace(
            send=AsyncMock(side_effect=send), notice=AsyncMock()
        )
        event = await worker.process(job.id, token, queued_delivery=True)
        assert event is not None
        # Durable state protects the handoff gap when the snapshot missed it.
        cleanup = await scope.get(IArtifactCleanup)
        assert await cleanup.sweep(()) == 0 and path.is_file()
        await (await scope.get(DownloadDelivery)).dispatch(event, str(uuid4()))
        if outcome == "sent":
            assert not path.exists()
        else:
            assert await cleanup.sweep(()) == 0 and path.exists()
