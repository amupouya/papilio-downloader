"""Real MySQL verification of Papilio scopes and transaction boundaries."""

import asyncio
import hashlib
import os
import secrets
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
from pydantic import SecretBytes, SecretStr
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
from src.modules.downloads.interfaces import IDownloadQueries, JobData, Jobs
from src.modules.messaging.inbox.public import IInbox
from src.modules.messaging.outbox.public import IOutbox
from src.modules.playlists.domain.records import PlaylistRejected
from src.modules.playlists.interfaces import IPlaylists
from src.modules.source_auth.app.sessions import SourceSessions
from src.modules.source_auth.domain.records import ProbeResult
from src.modules.source_auth.interfaces import SessionCipher, SessionData
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.infra.direct import DirectTransfer
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.interfaces import ISourceTransfers
from src.modules.storage.app.cleanup import ArtifactCleanup
from src.modules.storage.infra.files import LocalArtifacts
from tests.test_source_auth import cookie_export

pytestmark = pytest.mark.integration


async def playlist_call(container, method, *args):
    async with container() as scope:
        app = await scope.get(IPlaylists)
        return await getattr(app, method)(*args)


async def test_personal_playlist_creation_is_concurrent_idempotent_and_owned(
    container,
):
    first, second = await asyncio.gather(
        playlist_call(container, "create", 123, "same", "Music"),
        playlist_call(container, "create", 123, "same", "Music"),
    )
    assert first.id == second.id
    assert len(await playlist_call(container, "list", 123)) == 1
    assert await playlist_call(container, "list", 456) == ()
    with pytest.raises(PlaylistRejected, match="playlist_not_found"):
        await playlist_call(container, "get", 456, first.id)
    with pytest.raises(PlaylistRejected, match="idempotency_conflict"):
        await playlist_call(container, "create", 123, "same", "Different")
    await playlist_call(container, "rename", 123, first.id, 1, "Renamed")
    assert (
        await playlist_call(container, "create", 123, "same", "Music")
    ).title == "Renamed"


async def test_playlist_concurrent_edits_reject_overfill_and_stale_indices(
    container,
):
    value = await playlist_call(container, "create", 123, "edits", "Mix")
    value = await playlist_call(
        container,
        "add",
        123,
        value.id,
        1,
        tuple(f"https://example.com/{i}.mp3" for i in range(49)),
    )
    results = await asyncio.gather(
        *(
            playlist_call(
                container,
                "add",
                123,
                value.id,
                value.revision,
                (f"https://example.com/{i}.mp3",),
            )
            for i in [49, 50]
        ),
        return_exceptions=True,
    )
    assert sum(isinstance(r, PlaylistRejected) for r in results) == 1
    current = await playlist_call(container, "get", 123, value.id)
    assert len(current.urls) == 50
    with pytest.raises(PlaylistRejected, match="playlist_full"):
        await playlist_call(
            container,
            "add",
            123,
            value.id,
            current.revision,
            ("https://example.com/new.mp3",),
        )
    with pytest.raises(PlaylistRejected, match="playlist_changed"):
        await playlist_call(
            container, "remove", 123, value.id, value.revision, 0
        )
    with pytest.raises(PlaylistRejected, match="unsafe_url"):
        await playlist_call(
            container,
            "add",
            123,
            value.id,
            current.revision,
            ("http://127.0.0.1/private",),
        )
    assert (
        await playlist_call(container, "get", 123, value.id)
    ).urls == current.urls


async def test_playlist_snapshot_survives_edit_delete_and_replay(
    container,
):
    value = await playlist_call(
        container, "create", 123, "snapshot", "Original"
    )
    value = await playlist_call(
        container,
        "add",
        123,
        value.id,
        1,
        ("https://example.com/a.mp4", "https://example.com/b.mp3"),
    )
    first, second = await asyncio.gather(
        *(
            playlist_call(
                container,
                "download",
                123,
                value.id,
                value.revision,
                "playlist:snapshot",
                321,
            )
            for _ in range(2)
        )
    )
    assert first.id == second.id and first.playlist.urls == value.urls
    assert (await usage(container))["reserved"] == 50_000_000
    changed = await playlist_call(
        container, "move", 123, value.id, value.revision, 0, 1
    )
    await playlist_call(container, "delete", 123, value.id, changed.revision)
    assert not await playlist_call(container, "list", 123)
    replay = await playlist_call(
        container,
        "download",
        123,
        value.id,
        value.revision,
        "playlist:snapshot",
        999,
    )
    assert (
        replay.id == first.id
        and replay.status_message_id == 321
        and replay.playlist.urls == value.urls
    )
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(
                update(DownloadJobTable)
                .where(col(DownloadJobTable.id) == first.id)
                .values(
                    status="downloading",
                    lease_until=datetime.now(timezone.utc).replace(tzinfo=None)
                    - timedelta(seconds=1),
                )
            )
        jobs = await scope.get(Jobs)
        await jobs.recover()
        recovered = await jobs.get(first.id)
        assert recovered.playlist == first.playlist


@pytest.mark.parametrize("last", ["sent", "rejected", "unknown"])
async def test_playlist_receipts_order_and_member_source_report(
    container, tmp_path, last
):
    from src.modules.delivery.app.collections import OrderedDelivery
    from src.modules.delivery.interfaces import ItemData
    from src.modules.downloads.app.playlist_transfer import PlaylistTransfer
    from src.modules.storage.app.playlists import PlaylistArtifacts
    from src.modules.storage.infra.playlists import LocalPlaylistFiles

    urls = (
        "https://www.youtube.com/watch?v=sample",
        "https://open.spotify.com/track/sample",
    )
    value = await playlist_call(container, "create", 123, "delivery", "Mix")
    value = await playlist_call(container, "add", 123, value.id, 1, urls)
    job = await playlist_call(
        container,
        "download",
        123,
        value.id,
        value.revision,
        "playlist:delivery",
        321,
    )
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)

    class Source:
        async def download(self, id, token, url, progress):
            assert not MySQLUnitOfWork.current().in_transaction
            path = tmp_path / f"{id}-{token}.dat"
            path.write_bytes(b"media")
            path.with_suffix(".sha256").write_text(
                hashlib.sha256(b"media").hexdigest()
            )
            await progress(TransferProgress(bytes=5, percent=100))
            return SourceFile(
                5,
                "video.mp4" if url == urls[0] else "song.mp3",
                "https://soundcloud.com/artist/alternative",
            )

    class Gateway:
        calls = []

        async def send(self, request):
            assert not MySQLUnitOfWork.current().in_transaction
            assert request.origin_url == urls[request.item_index]
            self.calls.append(request.item_index)
            outcome = "sent" if request.item_index == 0 else last
            return DeliveryResult(
                outcome=outcome,
                message_id=1000 + request.item_index
                if outcome == "sent"
                else None,
            )

        async def progress(self, request):
            pass

    gateway = Gateway()
    source = Source()
    async with container() as scope:
        data = await scope.get(ItemData)
        worker = Worker(
            await scope.get(Jobs),
            await scope.get(Quotas),
            source,
            DeliveryCommands(gateway),
            ArtifactCleanup(LocalArtifacts(config)),
            ordered=OrderedDelivery(data, gateway),
            playlist_transfer=PlaylistTransfer(
                source, PlaylistArtifacts(LocalPlaylistFiles(config)), config
            ),
        )
        await worker.process(job.id)
        await worker.process(job.id)
        actual = await (await scope.get(Jobs)).get(job.id)
        report = await (await scope.get(IDownloadQueries)).source_report(123)
    assert gateway.calls == [0, 1]
    assert (
        actual.status
        == {
            "sent": "completed",
            "rejected": "partial",
            "unknown": "delivery_unknown",
        }[last]
    )
    quota = await usage(container)
    assert quota["consumed"] == (10 if last == "sent" else 5)
    assert quota["reserved"] == (50_000_000 - 5 if last == "unknown" else 0)
    counts = {r.source: r.files for r in report.sources}
    assert (
        counts["youtube"] == 1
        and counts["spotify"] == (1 if last == "sent" else 0)
        and counts["soundcloud"] == 0
    )
    assert bool(list(tmp_path.glob("*.items"))) == (last == "unknown")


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
            "downloader": settings.downloader.model_copy(
                update={
                    "source_session_key": SecretStr(secrets.token_urlsafe(32)),
                }
            ),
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


async def admit(
    container, key="update:1", owner=123, url="https://example.com/file.zip"
):
    async with container() as request:
        commands = await request.get(Commands)
        return await commands.admit(owner, key, url)


async def usage(container, owner=123):
    async with container() as request:
        return await (await request.get(Quotas)).usage(owner)


async def test_library_is_receipt_owned_replayable_and_addable_to_playlists(
    container,
):
    from src.modules.downloads.interfaces import IDownloadQueries

    async with container() as scope:
        commands = await scope.get(Commands)
        jobs = await scope.get(Jobs)
        job = await commands.admit(
            123, "library-original", "https://example.com/mix.mp3"
        )
        token = uuid4().hex
        assert await jobs.claim(job.id, token) is not None
        assert await jobs.delivering(
            job.id, token, 4800, "Morning mix.mp3", job.url
        )
        assert await jobs.finish(job.id, token, "completed", None, receipt=712)

        queries = await scope.get(IDownloadQueries)
        page = await queries.library(123, "morning", 0)
        assert len(page.items) == 1
        assert page.items[0].filename == "Morning mix.mp3"
        assert page.items[0].bytes == 4800

        replay = await commands.replay(123, job.id, "library-replay", 900)
        assert replay.id != job.id
        assert replay.url == job.url
        assert replay.status == "queued"
        with pytest.raises(Rejected, match="not_found"):
            await commands.replay(456, job.id, "foreign-replay", 901)

        playlists = await scope.get(IPlaylists)
        playlist = await playlists.create(123, "library-list", "Saved")
        appended = await playlists.add_library_item(
            123, playlist.id, job.id, playlist.revision
        )
        assert appended.urls == (job.url,)


async def test_playlist_download_new_excludes_confirmed_and_ambiguous_members(
    container,
):
    urls = (
        "https://example.com/already.mp3",
        "https://example.com/uncertain.mp4",
        "https://example.com/new.mp3",
    )
    async with container() as scope:
        commands = await scope.get(Commands)
        jobs = await scope.get(Jobs)
        confirmed = await commands.admit(123, "known:confirmed", urls[0])
        token = uuid4().hex
        await jobs.claim(confirmed.id, token)
        await jobs.delivering(confirmed.id, token, 100, "confirmed.mp3")
        await jobs.finish(confirmed.id, token, "completed", None, receipt=901)

        uncertain = await commands.admit(123, "known:uncertain", urls[1])
        token = uuid4().hex
        await jobs.claim(uncertain.id, token)
        await jobs.delivering(uncertain.id, token, 100, "uncertain.mp4")
        await jobs.finish(
            uncertain.id,
            token,
            "delivery_unknown",
            "delivery_unknown",
        )

        playlists = await scope.get(IPlaylists)
        playlist = await playlists.create(123, "new-only", "Only new")
        playlist = await playlists.add(
            123, playlist.id, playlist.revision, urls
        )
        result = await playlists.download_new(
            123, playlist.id, playlist.revision, "new-only-download", 902
        )
        assert result.playlist is not None
        assert result.playlist.urls == (urls[2],)
        replay = await playlists.download_new(
            123, playlist.id, playlist.revision, "new-only-download", 999
        )
        assert replay.id == result.id


async def test_playlist_retry_only_selects_definite_failed_and_unattempted(
    container,
):
    from datetime import datetime, timezone
    from uuid import UUID, uuid5

    from src.modules.delivery.domain.collections import ItemChange, ItemPlan
    from src.modules.delivery.interfaces import ItemData

    urls = tuple(f"https://example.com/member-{i}.mp3" for i in range(4))
    async with container() as scope:
        playlists = await scope.get(IPlaylists)
        value = await playlists.create(123, "retry-source", "Retry source")
        value = await playlists.add(123, value.id, value.revision, urls)
        original = await playlists.download(
            123, value.id, value.revision, "retry-original", 903
        )
        jobs = await scope.get(Jobs)
        token = uuid4().hex
        await jobs.claim(original.id, token)
        await jobs.delivering(original.id, token, 400, "collection")
        await jobs.finish(
            original.id,
            token,
            "partial",
            "collection_delivery_failed",
            receipt=1001,
        )

        data = await scope.get(ItemData)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        plans = tuple(
            ItemPlan(
                id=str(uuid5(UUID(original.id), f"delivery:{index}")),
                job_id=original.id,
                owner_id=123,
                artifact_token=token,
                item_index=index,
                total_items=len(urls),
                filename=f"member-{index}.mp3",
                bytes=100,
                created_at=now,
                source_url=url,
                origin_url=url,
            )
            for index, url in enumerate(urls)
        )
        await data.prepare(plans)
        await data.change(plans[0].id, ItemChange(status="sent", receipt=101))
        await data.change(plans[1].id, ItemChange(status="rejected"))
        await data.change(plans[2].id, ItemChange(status="unknown"))

        retried = await playlists.retry_failed(
            123, original.id, "retry-members", 904
        )
        assert retried.playlist is not None
        assert retried.playlist.urls == (urls[1], urls[3])
        with pytest.raises(Rejected, match="not_found"):
            await playlists.retry_failed(456, original.id, "foreign", 905)


async def test_duplicate_concurrent_admission_reserves_once(container):
    first, second = await asyncio.gather(admit(container), admit(container))
    assert first.id == second.id
    assert (await usage(container))["reserved"] == 50_000_000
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


async def test_alternative_source_survives_an_ambiguous_delivery(container):
    job = await admit(container, key="source:receipt")
    source = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    async with container() as request:
        jobs = await request.get(Jobs)
        assert await jobs.claim(job.id, "attempt")
        assert await jobs.delivering(
            job.id, "attempt", 100, "song.mp3", source
        )
        assert await jobs.finish(
            job.id, "attempt", "delivery_unknown", "delivery_unknown"
        )
    async with container() as request:
        record = await (await request.get(IDownloadQueries)).get(123, job.id)
        assert record.source_url == source
        assert job_view(record).source_url == source
        assert record.status == "delivery_unknown"
    assert (await usage(container))["consumed"] == 0
    assert (await usage(container))["reserved"] == 50_000_000


async def test_session_refresh_is_native_transactional_and_old_lease_is_fenced(
    container,
):
    async with container() as request:
        sessions = await request.get(SourceSessions)
        original = await sessions.import_cookie(
            "youtube", "test-account", SecretBytes(cookie_export())
        )
        lease = await sessions.checkout("youtube", "test-account")
        assert lease is not None
        assert "test-login-value" not in original.encrypted_cookies
        replaced = await sessions.import_cookie(
            "youtube", "test-account", SecretBytes(cookie_export("new-login"))
        )
        assert replaced.id == original.id and replaced.version > lease.version
        assert not await sessions.renewed(
            lease, SecretBytes(cookie_export("obsolete-login"))
        )
    async with container() as request:
        current = await (await request.get(SourceSessions)).checkout(
            "youtube", "test-account"
        )
        assert current is not None
        assert b"new-login" in current.cookies.get_secret_value()
        assert b"obsolete-login" not in current.cookies.get_secret_value()


async def test_session_check_renews_outside_database_transaction(
    container,
):
    class Probe:
        async def verify(self, material):
            assert not MySQLUnitOfWork.current().in_transaction
            return ProbeResult(
                "verified", SecretBytes(cookie_export("server-renewal"))
            )

    async with container() as request:
        sessions = SourceSessions(
            await request.get(SessionData),
            await request.get(SessionCipher),
            Probe(),
            await request.get(Runtime),
        )
        record = await sessions.import_cookie(
            "youtube", "test-account", SecretBytes(cookie_export())
        )
        assert await sessions.check(record.id)
    async with container() as request:
        sessions = await request.get(SourceSessions)
        record = await sessions.status("youtube", "test-account")
        assert record is not None and record.status == "active"
        assert (
            record.last_checked_at is not None
            and record.last_verified_at is not None
        )
        lease = await sessions.checkout("youtube", "test-account")
        assert (
            lease is not None
            and b"server-renewal" in lease.cookies.get_secret_value()
        )


async def test_revoked_session_requires_login_and_stops_scheduled_retries(
    container,
):
    class Probe:
        async def verify(self, material):
            return ProbeResult("login_required")

    async with container() as request:
        sessions = SourceSessions(
            await request.get(SessionData),
            await request.get(SessionCipher),
            Probe(),
            await request.get(Runtime),
        )
        record = await sessions.import_cookie(
            "youtube", "test-account", SecretBytes(cookie_export())
        )
        assert await sessions.check(record.id)
        assert await sessions.checkout("youtube", "test-account") is None
        assert record.id not in await sessions.due()


async def test_in_flight_auth_probe_cannot_overwrite_a_reimported_session(
    container,
):
    async with container() as request:
        sessions = await request.get(SourceSessions)

        class Probe:
            async def verify(self, material):
                await sessions.import_cookie(
                    "youtube",
                    "test-account",
                    SecretBytes(cookie_export("new-import")),
                )
                return ProbeResult(
                    "verified", SecretBytes(cookie_export("obsolete-probe"))
                )

        record = await sessions.import_cookie(
            "youtube", "test-account", SecretBytes(cookie_export())
        )
        checker = SourceSessions(
            await request.get(SessionData),
            await request.get(SessionCipher),
            Probe(),
            await request.get(Runtime),
        )
        assert not await checker.check(record.id)
    async with container() as request:
        sessions = await request.get(SourceSessions)
        lease = await sessions.checkout("youtube", "test-account")
        assert (
            lease is not None
            and b"new-import" in lease.cookies.get_secret_value()
        )
        assert b"obsolete-probe" not in lease.cookies.get_secret_value()


async def test_disabled_account_cannot_be_reactivated_by_old_renewal(
    container,
):
    async with container() as request:
        sessions = await request.get(SourceSessions)
        await sessions.import_cookie(
            "youtube", "test-account", SecretBytes(cookie_export())
        )
        lease = await sessions.checkout("youtube", "test-account")
        assert lease is not None
        assert await sessions.disable("youtube", "test-account")
        assert await sessions.checkout("youtube", "test-account") is None
        assert not await sessions.renewed(
            lease, SecretBytes(cookie_export("old-transfer"))
        )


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
            50_000_000,
            await request.get(ISourceTransfers),
            await request.get(IOutbox),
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
    assert (await usage(container))["reserved"] == 50_000_000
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

    async def download(self, id, token, url, progress, cookies=None):
        assert not MySQLUnitOfWork.current().in_transaction
        assert await progress(TransferProgress(bytes=17))
        content = b"complete-file-17b"
        assert len(content) == 17
        (self.root / f"{id}-{token}.dat").write_bytes(content)
        (self.root / f"{id}-{token}.sha256").write_text(
            hashlib.sha256(content).hexdigest()
        )
        return SourceFile(17, "file.zip")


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
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    artifacts = ArtifactCleanup(
        LocalArtifacts(Runtime(service_key="x" * 32, artifact_root=tmp_path))
    )
    async with container() as request:
        worker = Worker(
            await request.get(Jobs),
            await request.get(Quotas),
            SourceTransfers(
                transfer, transfer, ExtractorProcess(config), config
            ),
            DeliveryCommands(delivery),
            artifacts,
        )
        await worker.process(job.id)
        await worker.process(job.id)
    assert delivery.calls == 1
    consumed = 17 if outcome == "sent" else 0
    ambiguous = outcome in {"unknown", "sent_without_receipt"}
    held = 50_000_000 if ambiguous else 0
    assert (await usage(container))["consumed"] == consumed
    assert (await usage(container))["reserved"] == held
    assert (
        any(p.name != ".artifact-locks" for p in tmp_path.iterdir())
        == ambiguous
    )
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


async def test_archive_event_is_durable_then_verified_before_local_removal(
    container, tmp_path
):
    from src.modules.storage.domain.collections import ArchiveReceipt
    from src.modules.storage.domain.messages import ARCHIVE_GROUP, ARCHIVE_KIND
    from src.modules.storage.tasks.schedulers import ArchiveAttemptTask

    job = await admit(
        container,
        key="archive-overlap",
        url="https://www.youtube.com/watch?v=jNQXAC9IVRw",
    )

    class Archive:
        enabled = True

        def __init__(self):
            self.tokens = []

        async def persist(self, token):
            assert not MySQLUnitOfWork.current().in_transaction
            self.tokens.append(token)
            return ArchiveReceipt(job.id, token, ())

    class Delivery:
        async def send(self, request):
            assert not MySQLUnitOfWork.current().in_transaction
            return DeliveryResult(outcome="sent", message_id=99)

        async def notice(self, request):
            raise AssertionError("unexpected delivery notice")

    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    artifacts = ArtifactCleanup(LocalArtifacts(config))
    archive = Archive()
    async with container() as request:
        outbox = await request.get(IOutbox)
        worker = Worker(
            await request.get(Jobs),
            await request.get(Quotas),
            SourceTransfers(
                ControlledTransfer(tmp_path),
                ControlledTransfer(tmp_path),
                ExtractorProcess(config),
                config,
            ),
            DeliveryCommands(Delivery()),
            artifacts,
            data=await request.get(Jobs),
            outbox=outbox,
            archive=archive,
        )
        await asyncio.wait_for(worker.process(job.id), timeout=5)
        persisted = await (await request.get(Jobs)).get(job.id)
        assert persisted is not None and persisted.token is not None
        message = await outbox.get(persisted.token)
        assert message is not None
        assert (message.group, message.kind, message.aggregate_id) == (
            ARCHIVE_GROUP,
            ARCHIVE_KIND,
            persisted.token,
        )
        assert list(tmp_path.iterdir())
        task = ArchiveAttemptTask(
            await request.get(IInbox), outbox, archive, artifacts
        )
        await task.run(message.id)
        await task.run(message.id)
    async with container() as request:
        persisted = await (await request.get(Jobs)).get(job.id)
    assert persisted is not None and persisted.status == "completed"
    assert archive.tokens == [persisted.token]
    assert not any(p.name != ".artifact-locks" for p in tmp_path.iterdir())


async def test_archive_scheduler_queues_old_local_attempts(
    container, tmp_path
):
    from src.modules.storage.tasks.schedulers import ArchiveOldAttempts

    job = await admit(
        container,
        key="archive-old",
        url="https://www.youtube.com/watch?v=jNQXAC9IVRw",
    )
    token = str(uuid4())
    async with container() as request:
        jobs = await request.get(Jobs)
        assert await jobs.claim(job.id, token) is not None
        assert await jobs.delivering(job.id, token, 9, "video.mp4")
        assert await jobs.finish(job.id, token, "completed", None, receipt=99)
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    path = tmp_path / f"{job.id}-{token}.dat"
    path.write_bytes(b"old media")
    os.utime(path, (datetime.now().timestamp() - 601,) * 2)

    class Archive:
        enabled = True

    async with container() as request:
        outbox = await request.get(IOutbox)
        scheduler = ArchiveOldAttempts(
            await request.get(JobData),
            ArtifactCleanup(LocalArtifacts(config)),
            outbox,
            Archive(),
        )
        await scheduler.run()
        message = await outbox.get(token)

    assert message is not None
    assert message.group == "storage.archive.v1"
    assert message.kind == "storage.archive.requested.v1"
    assert message.aggregate_id == token
    assert path.exists()


async def test_archive_failure_keeps_local_file_for_durable_retry(
    container, tmp_path
):
    from src.modules.storage.domain.messages import ARCHIVE_GROUP
    from src.modules.storage.tasks.schedulers import ArchiveAttemptTask

    job = await admit(
        container,
        key="archive-retry",
        url="https://www.youtube.com/watch?v=jNQXAC9IVRw",
    )

    class Archive:
        enabled = True

        async def persist(self, token):
            raise RuntimeError("storage_unavailable")

    class Delivery:
        async def send(self, request):
            return DeliveryResult(outcome="sent", message_id=99)

        async def notice(self, request):
            raise AssertionError("unexpected delivery notice")

    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    artifacts = ArtifactCleanup(LocalArtifacts(config))
    async with container() as request:
        outbox = await request.get(IOutbox)
        worker = Worker(
            await request.get(Jobs),
            await request.get(Quotas),
            SourceTransfers(
                ControlledTransfer(tmp_path),
                ControlledTransfer(tmp_path),
                ExtractorProcess(config),
                config,
            ),
            DeliveryCommands(Delivery()),
            artifacts,
            data=await request.get(JobData),
            outbox=outbox,
            archive=Archive(),
        )
        await worker.process(job.id)
        persisted = await (await request.get(Jobs)).get(job.id)
        assert persisted is not None and persisted.token is not None
        message = await outbox.get(persisted.token)
        assert message is not None and message.group == ARCHIVE_GROUP
        task = ArchiveAttemptTask(
            await request.get(IInbox), outbox, Archive(), artifacts
        )
        with pytest.raises(RuntimeError, match="storage_unavailable"):
            await task.run(message.id)

    assert list(tmp_path.iterdir())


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
            SourceTransfers(
                DirectTransfer(config),
                ExtractorProcess(config),
                ExtractorProcess(config),
                config,
            ),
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
    assert not any(p.name != ".artifact-locks" for p in tmp_path.iterdir())


@pytest.mark.parametrize("second", ["sent", "rejected", "unknown"])
async def test_collection_sends_in_order_and_charges_only_confirmed_members(
    container, tmp_path, second
):
    from zipfile import ZipFile

    from downloader_bot.config.settings import BotSettings
    from downloader_bot.infra.artifacts import SharedArtifactReader
    from src.modules.delivery.app.collections import OrderedDelivery
    from src.modules.delivery.interfaces import ItemData
    from src.modules.sources.domain.artifacts import SourceMember
    from src.modules.storage.app.collections import CollectionArtifacts
    from src.modules.storage.infra.collections import LocalCollections

    job = await admit(container, key="collection:" + second)
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    names = ("media-1.mp4", "media-2.mp3", "media-3.mp4")
    contents = (b"first", b"second", b"third")

    class CollectionSource:
        async def download(self, id, token, url, progress):
            path = tmp_path / f"{id}-{token}.dat"
            with ZipFile(path, "w") as archive:
                for name, content in zip(names, contents, strict=True):
                    archive.writestr(name, content)
            path.with_suffix(".sha256").write_text(
                hashlib.sha256(path.read_bytes()).hexdigest()
            )
            await progress(
                TransferProgress(
                    bytes=sum(map(len, contents)),
                    percent=100,
                    completed_items=3,
                    total_items=3,
                )
            )
            return SourceFile(
                path.stat().st_size,
                "collection",
                members=tuple(
                    SourceMember(
                        name,
                        name,
                        len(content),
                        "https://soundcloud.com/artist/" + name,
                    )
                    for name, content in zip(names, contents, strict=True)
                ),
            )

    reader = SharedArtifactReader(
        BotSettings(
            token=SecretStr("test"),
            service_key=SecretStr("x" * 32),
            artifact_root=tmp_path,
        )
    )

    class Gateway:
        calls = []

        async def send(self, request):
            assert not MySQLUnitOfWork.current().in_transaction
            assert (
                reader.verified_path(request).read_bytes()
                == contents[request.item_index]
            )
            assert request.filename != "collection.zip"
            assert request.source_url == (
                "https://soundcloud.com/artist/" + names[request.item_index]
            )
            self.calls.append(request.item_index)
            outcome = second if request.item_index == 1 else "sent"
            return DeliveryResult(
                outcome=outcome,
                message_id=100 + request.item_index
                if outcome == "sent"
                else None,
            )

    gateway = Gateway()
    async with container() as request:
        data = await request.get(ItemData)
        ordered = OrderedDelivery(data, gateway)
        worker = Worker(
            await request.get(Jobs),
            await request.get(Quotas),
            CollectionSource(),
            DeliveryCommands(gateway),
            ArtifactCleanup(LocalArtifacts(config)),
            CollectionArtifacts(LocalCollections(config)),
            ordered,
        )
        await worker.process(job.id)
        await worker.process(job.id)
        actual = await (await request.get(Jobs)).get(job.id)
        rows = await data.by_job(job.id)
    assert gateway.calls == ([0, 1, 2] if second == "sent" else [0, 1])
    confirmed = 16 if second == "sent" else 5
    assert actual.status == (
        "completed"
        if second == "sent"
        else "partial"
        if second == "rejected"
        else "delivery_unknown"
    )
    assert actual.sent_items == (3 if second == "sent" else 1)
    assert (await usage(container))["consumed"] == confirmed
    assert (await usage(container))["reserved"] == (
        50_000_000 - confirmed if second == "unknown" else 0
    )
    assert rows[0].receipt == 100
    assert [row.source_url for row in rows] == [
        "https://soundcloud.com/artist/" + name for name in names
    ]
    assert rows[1].status == second
    assert rows[2].status == ("sent" if second == "sent" else "pending")
    assert bool(list(tmp_path.glob("*.items"))) == (second == "unknown")


async def test_collection_unknown_intent_is_not_resent_and_is_owner_fenced(
    container,
):
    from uuid import UUID

    from downloader_contracts.api import DeliveryRequest
    from src.modules.delivery.app.collections import OrderedDelivery
    from src.modules.delivery.domain.evidence import DeliveryEvidence
    from src.modules.delivery.interfaces import ItemData

    job = await admit(container, key="intent-fencing")
    token = uuid4()
    requests = tuple(
        DeliveryRequest(
            id=UUID(job.id),
            token=token,
            owner_id=123,
            filename=f"{i}.mp4",
            bytes=5,
            item_index=i,
            total_items=2,
        )
        for i in range(2)
    )

    class Gateway:
        async def send(self, request):
            raise AssertionError(
                "An interrupted sending intent must not resend"
            )

    async with container() as scope:
        ordered = OrderedDelivery(await scope.get(ItemData), Gateway())
        await ordered.prepare(requests)
        row, claimed = await ordered.claim(requests[0])
        assert claimed and row.status == "pending"
        foreign = requests[0].model_copy(update={"owner_id": 999})
        with pytest.raises(ValueError, match="collection_delivery_conflict"):
            await ordered.record(foreign, DeliveryEvidence("sent", 100))
        calls = []

        async def observe(*args):
            calls.append(args)
            return True

        result = await ordered.send_collection(requests, observe)
        assert result.outcome == "unknown" and not calls
        assert result.confirmed.sent_items == 0


async def test_collection_receipt_and_partial_quota_roll_back_atomically(
    container,
):
    from uuid import UUID

    from downloader_contracts.api import DeliveryRequest
    from src.modules.delivery.app.collections import OrderedDelivery
    from src.modules.delivery.domain.evidence import DeliveryEvidence
    from src.modules.delivery.interfaces import ItemData

    job = await admit(container, key="receipt-rollback")
    token = uuid4()
    requests = tuple(
        DeliveryRequest(
            id=UUID(job.id),
            token=token,
            owner_id=123,
            filename=f"{i}.mp4",
            bytes=5,
            item_index=i,
            total_items=2,
        )
        for i in range(2)
    )
    async with container() as scope:
        data = await scope.get(ItemData)
        ordered = OrderedDelivery(data, None)
        await ordered.prepare(requests)
        await ordered.claim(requests[0])
        quotas = await scope.get(Quotas)

        @transactional
        async def interrupted_ack():
            await ordered.record(requests[0], DeliveryEvidence("sent", 100))
            await quotas.record_delivery(job.id, 5)
            raise RuntimeError("interrupted before commit")

        with pytest.raises(RuntimeError):
            await interrupted_ack()
        assert (await data.by_job(job.id))[0].status == "sending"
        assert (await quotas.usage(123))["consumed"] == 0
        assert (await quotas.usage(123))["reserved"] == 50_000_000


async def test_source_report_counts_owned_receipts_beyond_history_page(
    container,
):
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            for i in range(12):
                unit.session.add(
                    DownloadJobTable(
                        id=str(uuid4()),
                        created_at=datetime.now(timezone.utc).replace(
                            tzinfo=None
                        ),
                        owner_id=123,
                        request_key=f"report:{i}",
                        url="https://www.youtube.com/watch?v=test",
                        status="completed",
                        receipt=i + 1,
                    )
                )
            for status, sent, receipt, owner, total in (
                ("partial", 2, None, 123, 5),
                ("delivery_unknown", 1, None, 123, 5),
                ("delivery_unknown", 0, None, 123, 1),
                ("failed", 0, None, 123, 1),
                ("completed", 5, 100, 123, 5),
                ("completed", 0, 200, 999, 1),
            ):
                unit.session.add(
                    DownloadJobTable(
                        id=str(uuid4()),
                        created_at=datetime.now(timezone.utc).replace(
                            tzinfo=None
                        ),
                        owner_id=owner,
                        request_key=str(uuid4()),
                        url="https://open.spotify.com/track/test",
                        status=status,
                        sent_items=sent,
                        receipt=receipt,
                        total_items=total,
                        source_url="https://soundcloud.com/test/related",
                    )
                )
        queries = await scope.get(IDownloadQueries)
        result = await queries.source_report(123)
        counts = {row.source: row.files for row in result.sources}
        assert result.total_files == 20
        assert counts["youtube"] == 12
        assert counts["spotify"] == 8
        assert counts["soundcloud"] == 0
        assert sum(row.percent_tenths for row in result.sources) == 1000
        assert (await queries.source_report(456)).total_files == 0


async def tip_call(container, method, *args):
    from src.modules.billing.app.tips import TipCommands

    async with container() as scope:
        return await getattr(await scope.get(TipCommands), method)(*args)


async def test_stars_concurrent_orders_checkout_and_capture_are_idempotent(
    container,
):
    from downloader_contracts.tips import TipCheckout, TipCreate, TipReceipt
    from src.modules.billing.domain.tips import TipRejected

    body = TipCreate(request_key="support:1", amount=7, terms="voluntary-v1")
    first, second = await asyncio.gather(
        tip_call(container, "create", 123, body),
        tip_call(container, "create", 123, body),
    )
    assert first.id == second.id
    base = dict(
        owner_id=123, payload=f"tip:v1:{first.id}", amount=7, currency="XTR"
    )
    results = await asyncio.gather(
        *(
            tip_call(container, "check", TipCheckout(**base, query_id=key))
            for key in ["one", "two"]
        ),
        return_exceptions=True,
    )
    assert sum(isinstance(result, TipRejected) for result in results) == 1
    winning = "one" if results[0] is None else "two"
    await tip_call(container, "check", TipCheckout(**base, query_id=winning))
    receipt = TipReceipt(**base, charge_id="native-charge-one")
    first, second = await asyncio.gather(
        tip_call(container, "capture", receipt),
        tip_call(container, "capture", receipt),
    )
    assert first.state == second.state == "paid"
    assert (await usage(container))["consumed"] == 0
    assert (await usage(container))["reserved"] == 0
    with pytest.raises(TipRejected, match="tip_charge_conflict"):
        await tip_call(
            container,
            "capture",
            receipt.model_copy(update={"charge_id": "different"}),
        )


async def test_stars_mismatches_rollback_and_refund_cannot_be_undone(
    container,
):
    from downloader_contracts.tips import TipCheckout, TipCreate, TipReceipt
    from src.modules.billing.domain.tips import TipRejected

    order = await tip_call(
        container,
        "create",
        123,
        TipCreate(request_key="support:2", amount=5, terms="voluntary-v1"),
    )
    receipt = TipReceipt(
        owner_id=123,
        payload=f"tip:v1:{order.id}",
        amount=5,
        currency="XTR",
        charge_id="native-charge-two",
        refunded=True,
    )
    for changes, code in [
        ({"owner_id": 456}, "tip_not_found"),
        ({"amount": 6}, "tip_amount_mismatch"),
    ]:
        with pytest.raises(TipRejected, match=code):
            await tip_call(
                container, "capture", receipt.model_copy(update=changes)
            )
    await tip_call(
        container,
        "check",
        TipCheckout(
            owner_id=123,
            payload=receipt.payload,
            amount=5,
            currency="XTR",
            query_id="valid",
        ),
    )
    assert (await tip_call(container, "capture", receipt)).state == "refunded"
    # Recovery may encounter a refund before the original incoming transaction.
    assert (
        await tip_call(
            container,
            "capture",
            receipt.model_copy(update={"refunded": False}),
        )
    ).state == "refunded"
    other = await tip_call(
        container,
        "create",
        123,
        TipCreate(request_key="support:3", amount=5, terms="voluntary-v1"),
    )
    with pytest.raises(TipRejected, match="tip_charge_conflict"):
        await tip_call(
            container,
            "capture",
            receipt.model_copy(update={"payload": f"tip:v1:{other.id}"}),
        )


async def test_stars_recovery_captures_lost_update_and_support_is_durable(
    container,
):
    from downloader_bot.app.tips import TipRequests
    from downloader_bot.infra.stars import LedgerPage
    from downloader_contracts.tips import TipCreate, TipReceipt
    from src.modules.billing.infra.tables import PaymentSupportTable

    order = await tip_call(
        container,
        "create",
        123,
        TipCreate(request_key="lost", amount=1, terms="voluntary-v1"),
    )
    receipt = TipReceipt(
        owner_id=123,
        payload=f"tip:v1:{order.id}",
        amount=1,
        currency="XTR",
        charge_id="lost-update",
    )

    class Remote:
        async def tip_capture(self, body):
            return await tip_call(container, "capture", body)

    class Ledger:
        async def page(self, offset):
            return LedgerPage(100 if offset == 0 else 1, (receipt,))

    app = TipRequests(Remote(), Ledger())
    assert await app.recover_page(0) == 100
    assert await app.recover_page(100) == 0
    assert (await tip_call(container, "capture", receipt)).state == "paid"
    await tip_call(
        container, "request_support", 123, "Please review my receipt"
    )
    async with container() as scope:
        result = await (await scope.get(MySQLUnitOfWork)).execute(
            select(PaymentSupportTable)
        )
        row = result.scalar_one()
        assert row.owner_id == 123 and row.text == "Please review my receipt"


async def test_stars_payloadless_refund_before_capture_and_conflict_rollback(
    container,
):
    from downloader_contracts.tips import TipCreate, TipReceipt, TipRefund
    from src.modules.billing.domain.tips import TipRejected

    order = await tip_call(
        container,
        "create",
        123,
        TipCreate(request_key="payloadless", amount=9, terms="voluntary-v1"),
    )
    refund = TipRefund(owner_id=123, amount=9, charge_id="payloadless-refund")
    await tip_call(container, "refund", refund)
    receipt = TipReceipt(
        owner_id=123,
        payload=f"tip:v1:{order.id}",
        amount=9,
        currency="XTR",
        charge_id=refund.charge_id,
    )
    assert (await tip_call(container, "capture", receipt)).state == "refunded"
    with pytest.raises(TipRejected, match="tip_refund_conflict"):
        await tip_call(
            container, "refund", refund.model_copy(update={"owner_id": 456})
        )
    assert (await tip_call(container, "capture", receipt)).state == "refunded"


async def test_stars_scan_cursor_is_durable_and_rejects_stale_advance(
    container,
):
    assert await tip_call(container, "scan_offset") == 0
    await tip_call(container, "advance_scan", 0, 100)
    assert await tip_call(container, "scan_offset") == 100
    await tip_call(container, "advance_scan", 0, 200)
    assert await tip_call(container, "scan_offset") == 100
    await tip_call(container, "advance_scan", 100, 0)
    assert await tip_call(container, "scan_offset") == 0


async def test_artifact_sweep_reads_mysql_active_attempts(container, tmp_path):
    import time
    from uuid import uuid4

    from src.modules.downloads.interfaces import JobData

    job = await admit(container)
    token = str(uuid4())
    path = tmp_path / f"{job.id}-{token}.dat"
    path.write_bytes(b"cleanup-test")
    os.utime(path, (time.time() - 601,) * 2)
    async with container() as scope:
        jobs = await scope.get(Jobs)
        artifacts = ArtifactCleanup(
            LocalArtifacts(
                Runtime(service_key="x" * 32, artifact_root=tmp_path)
            )
        )
        worker = Worker(
            jobs,
            await scope.get(Quotas),
            ControlledTransfer(tmp_path),
            DeliveryCommands(ControlledDelivery("sent")),
            artifacts,
            data=await scope.get(JobData),
        )
        assert await worker._claim(job.id, token)
        assert await worker.clean_artifacts() == 0
        assert path.exists()
        assert await worker.completion.finish(
            job.id, token, "failed", "transfer_failed", consumed=0
        )
        assert await worker.clean_artifacts() == 1
        assert not path.exists()


async def test_admission_publication_observes_committed_job_and_quota(
    container,
    monkeypatch,
):
    from papilio.infra.db.transaction import active_transaction

    from src.modules.downloads.tasks.schedulers import Download

    seen = []

    async def enqueue(id):
        assert active_transaction() is None
        async with container() as scope:
            jobs = await scope.get(Jobs)
            job = await jobs.get(id)
            assert job is not None and job.status == "queued"
        assert (await usage(container))["reserved"] == 50_000_000
        seen.append(id)

    monkeypatch.setattr(Download, "enqueue", enqueue)
    job = await admit(container, "publication")
    assert seen == [job.id]


async def test_playlist_publishes_only_after_outer_commit(
    container, monkeypatch
):
    from papilio.infra.db.transaction import active_transaction

    from src.modules.downloads.tasks.schedulers import Download

    seen = []

    async def enqueue(id):
        assert active_transaction() is None
        async with container() as scope:
            job = await (await scope.get(Jobs)).get(id)
            assert job is not None and job.playlist is not None
        seen.append(id)

    monkeypatch.setattr(Download, "enqueue", enqueue)
    value = await playlist_call(container, "create", 123, "publish", "Music")
    value = await playlist_call(
        container, "add", 123, value.id, 1, ("https://example.com/file.mp3",)
    )
    job = await playlist_call(
        container,
        "download",
        123,
        value.id,
        value.revision,
        "publish-playlist",
        None,
    )
    assert seen == [job.id]


async def test_failed_publication_keeps_accepted_job_recoverable(
    container,
    monkeypatch,
):
    from src.modules.downloads.tasks.schedulers import Download

    async def unavailable(id):
        raise ConnectionError("private transport detail")

    monkeypatch.setattr(Download, "enqueue", unavailable)
    job = await admit(container, "transport-failure")
    async with container() as scope:
        pending = await (await scope.get(Jobs)).recover()
    assert job.id in pending
    assert (await usage(container))["reserved"] == 50_000_000


async def test_outbox_rolls_back_with_outer_admission(container, monkeypatch):
    from src.modules.downloads.tasks.schedulers import Download
    from src.modules.messaging.outbox.public import IOutbox

    published = []

    async def enqueue(id):
        published.append(id)

    monkeypatch.setattr(Download, "enqueue", enqueue)
    id = None
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        commands = await scope.get(Commands)
        with pytest.raises(RuntimeError, match="rollback"):
            async with unit.transaction():
                job = await commands.admit(
                    123, "rolled-back", "https://example.com/a.mp3"
                )
                id = job.id
                assert published == []
                raise RuntimeError("rollback")
    async with container() as scope:
        assert await (await scope.get(Jobs)).get(id) is None
        assert await (await scope.get(IOutbox)).get(id) is None
    assert (await usage(container))["reserved"] == 0


async def test_outbox_concurrent_admission_has_one_immutable_message(
    container,
):
    from downloader_contracts.messaging import Message
    from src.modules.messaging.outbox.infra.tables import OutboxTable
    from src.modules.messaging.outbox.public import IOutbox

    first, second = await asyncio.gather(
        admit(container, "one-event"), admit(container, "one-event")
    )
    assert first.id == second.id
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            rows = (await unit.execute(select(OutboxTable))).scalars().all()
            assert len(rows) == 1 and not rows[0].acknowledged
        outbox = await scope.get(IOutbox)
        with pytest.raises(ValueError, match="outbox_message_conflict"):
            await outbox.add((Message(first.id, "other", "bad", first.id),))
        assert (await outbox.get(first.id)).group == "downloads.transfer.v1"


async def test_inbox_concurrent_claim_group_and_stale_token_are_fenced(
    container,
):
    from src.modules.downloads.domain.messages import DOWNLOAD_GROUP
    from src.modules.messaging.inbox.infra.tables import InboxTable
    from src.modules.messaging.inbox.public import IInbox
    from src.modules.messaging.outbox.infra.tables import OutboxTable

    job = await admit(container, "inbox-claim")

    async def begin():
        async with container() as scope:
            return await (await scope.get(IInbox)).begin(
                job.id, DOWNLOAD_GROUP
            )

    tokens = await asyncio.gather(begin(), begin())
    assert sum(t is not None for t in tokens) == 1
    token = next(t for t in tokens if t is not None)
    async with container() as scope:
        inbox = await scope.get(IInbox)
        with pytest.raises(ValueError, match="message_group_mismatch"):
            await inbox.begin(job.id, "different-consumer")
        await inbox.finish(job.id, DOWNLOAD_GROUP, "stale-token")
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            row = (
                await unit.execute(
                    select(OutboxTable).where(col(OutboxTable.id) == job.id)
                )
            ).scalar_one()
            assert not row.acknowledged
        await inbox.finish(job.id, DOWNLOAD_GROUP, token)
        assert await inbox.begin(job.id, DOWNLOAD_GROUP) is None
        async with unit.transaction():
            assert (
                (await unit.execute(select(InboxTable))).scalar_one().completed
            )
            assert (
                (await unit.execute(select(OutboxTable)))
                .scalar_one()
                .acknowledged
            )


async def test_inbox_expired_attempt_retries_and_old_owner_cannot_ack(
    container,
):
    from src.modules.downloads.domain.messages import DOWNLOAD_GROUP
    from src.modules.messaging.inbox.infra.tables import InboxTable
    from src.modules.messaging.inbox.public import IInbox
    from src.modules.messaging.outbox.infra.tables import OutboxTable

    job = await admit(container, "inbox-expired")
    async with container() as scope:
        inbox = await scope.get(IInbox)
        old = await inbox.begin(job.id, DOWNLOAD_GROUP)
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(
                update(InboxTable)
                .where(col(InboxTable.message_id) == job.id)
                .values(
                    lease_until=datetime.now(timezone.utc).replace(tzinfo=None)
                    - timedelta(seconds=1)
                )
            )
        new = await inbox.begin(job.id, DOWNLOAD_GROUP)
        assert new and new != old
        await inbox.finish(job.id, DOWNLOAD_GROUP, old)
        async with unit.transaction():
            assert (
                not (await unit.execute(select(OutboxTable)))
                .scalar_one()
                .acknowledged
            )
        await inbox.finish(job.id, DOWNLOAD_GROUP, new)


async def test_native_subscriber_suppresses_duplicate_without_holding_db_lock(
    container,
):
    from src.modules.downloads.tasks.schedulers import Download
    from src.modules.messaging.inbox.infra.tables import InboxTable
    from src.modules.messaging.inbox.public import IInbox
    from src.modules.messaging.outbox.public import IOutbox

    entered, finish = asyncio.Event(), asyncio.Event()
    calls = []
    job = await admit(container, "native-duplicate")

    class ControlledWorker:
        def __init__(self, jobs, quotas):
            self.jobs, self.quotas = jobs, quotas

        async def process(self, id, token=None):
            assert await self.jobs.claim(id, token)
            calls.append(id)
            entered.set()
            await finish.wait()
            await self.complete(id, token)

        @transactional
        async def complete(self, id, token):
            assert await self.jobs.finish(id, token, "failed", "test_failure")
            await self.quotas.settle(id, 0)

    async def consume():
        async with container() as scope:
            jobs = await scope.get(Jobs)
            worker = ControlledWorker(jobs, await scope.get(Quotas))
            subscriber = Download(
                worker, jobs, await scope.get(IInbox), await scope.get(IOutbox)
            )
            await subscriber.run(job.id)

    first = asyncio.create_task(consume())
    await asyncio.wait_for(entered.wait(), 2)
    try:
        # The duplicate finishes while the first transfer remains blocked.
        await asyncio.wait_for(consume(), 1)
    finally:
        finish.set()
        await first
    await consume()
    assert calls == [job.id]
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            assert (
                (await unit.execute(select(InboxTable))).scalar_one().completed
            )
    assert (await usage(container))["reserved"] == 0


async def test_outbox_republishes_after_transport_failure_without_readmission(
    container, monkeypatch
):
    from papilio.infra.db.transaction import active_transaction

    from src.modules.downloads.tasks.schedulers import Download
    from src.modules.messaging.outbox.infra.tables import OutboxTable
    from src.modules.messaging.outbox.public import IOutbox

    published = []

    async def fail(id):
        raise ConnectionError("secret transport details")

    monkeypatch.setattr(Download, "enqueue", fail)
    job = await admit(container, "durable-republish")
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(
                update(OutboxTable).values(
                    next_attempt_at=datetime.now(timezone.utc).replace(
                        tzinfo=None
                    )
                    - timedelta(seconds=1)
                )
            )

        async def publish(id):
            assert active_transaction() is None
            published.append(id)

        monkeypatch.setattr(Download, "enqueue", publish)
        await (await scope.get(IOutbox)).flush()
    assert published == [job.id]
    assert (await usage(container))["reserved"] == 50_000_000


async def test_recovery_stages_legacy_queued_jobs_without_new_reservation(
    container,
):
    from src.modules.downloads.interfaces import IDownloadWorker
    from src.modules.messaging.outbox.infra.tables import OutboxTable

    job = await admit(container, "legacy-queued")
    async with container() as scope:
        unit = await scope.get(MySQLUnitOfWork)
        async with unit.transaction():
            await unit.execute(delete(OutboxTable))
        pending = await (await scope.get(IDownloadWorker)).pending()
        assert job.id in pending
        assert (
            await (await scope.get(IOutbox)).get(job.id)
        ).aggregate_id == job.id
    assert (await usage(container))["reserved"] == 50_000_000


async def test_media_metadata_is_durable_owned_and_collection_specific(
    container,
):
    from downloader_contracts.api import DeliveryRequest
    from downloader_contracts.media import MediaMetadata
    from src.modules.delivery.interfaces import IOrderedDelivery

    job = await admit(container, key="metadata")
    token = uuid4()
    first = MediaMetadata(
        provider="instagram", description="Original <caption>", likes=0
    )
    second = MediaMetadata(
        provider="instagram", description="Second slide", comments=23
    )
    async with container() as scope:
        jobs = await scope.get(Jobs)
        assert await jobs.claim(job.id, str(token))
        assert await jobs.delivering(
            job.id, str(token), 20, "Collection", None, first.model_dump()
        )
        delivery = await scope.get(IOrderedDelivery)
        requests = tuple(
            DeliveryRequest(
                id=job.id,
                token=token,
                owner_id=123,
                filename=f"{index}.mp4",
                bytes=10,
                item_index=index,
                total_items=2,
                media=media,
            )
            for index, media in enumerate((first, second))
        )
        await delivery.prepare(requests)
    async with container() as scope:
        queries = await scope.get(IDownloadQueries)
        assert (await queries.media(123, job.id, -1))["likes"] == 0
        assert (await queries.media(123, job.id, 0))[
            "description"
        ] == "Original <caption>"
        assert (await queries.media(123, job.id, 1))["comments"] == 23
        assert await queries.media(123, job.id, 2) is None
        with pytest.raises(Rejected, match="not_found"):
            await queries.media(456, job.id, 0)
        delivery = await scope.get(IOrderedDelivery)
        changed = requests[0].model_copy(update={"media": second})
        with pytest.raises(ValueError, match="collection_delivery_conflict"):
            await delivery.prepare((changed, requests[1]))
