"""Native DB and HTTP delivery with external source/Telegram doubles."""

import asyncio
import hashlib
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import SendVideo
from aiogram.types import FSInputFile
from aiohttp.test_utils import TestClient, TestServer

from downloader_bot.app.delivery import DocumentDelivery
from downloader_bot.config.settings import BotSettings
from downloader_bot.gateway import Gateway as BotGateway
from downloader_bot.infra.artifacts import SharedArtifactReader
from downloader_bot.infra.telegram import TelegramClient
from downloader_contracts.api import TransferProgress
from src.config.settings import Runtime
from src.modules.delivery.interfaces import (
    ITelegramReferences,
)
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.dispatch import DownloadDelivery
from src.modules.downloads.app.worker import Worker
from src.modules.downloads.interfaces import Jobs
from src.modules.messaging.outbox.public import IOutbox
from src.modules.sources.domain.artifacts import SourceFile
from tests.integration.test_native_persistence import (
    container as native_container,
)

container = native_container
pytestmark = pytest.mark.integration
URL = "https://www.youtube.com/watch?v=abcdefghijk&token=owner-only"


class SourceEngineDouble:
    def __init__(self, root: Path):
        self.root, self.calls = root, 0

    async def download(self, id, token, url, progress, cookies=None, **kwargs):
        self.calls += 1
        data = b"controlled-external-source-video"
        path = self.root / f"{id}-{token}.dat"
        await asyncio.to_thread(self.root.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, data)
        await asyncio.to_thread(
            path.with_suffix(".sha256").write_text,
            hashlib.sha256(data).hexdigest(),
        )
        assert await progress(TransferProgress(bytes=len(data)))
        return SourceFile(len(data), "clip.mp4")


class TelegramDouble:
    id = 123

    def __init__(self):
        self.uploads, self.replays, self.calls = 0, 0, 0
        self.unknown, self.invalid = False, False

    async def send_video(self, owner, video, **kwargs):
        self.calls += 1
        if isinstance(video, FSInputFile):
            assert (
                Path(video.path).read_bytes()
                == b"controlled-external-source-video"
            )
            self.uploads += 1
            ref = "confirmed-video-reference"
        else:
            assert video == "confirmed-video-reference"
            self.replays += 1
            if self.invalid:
                raise TelegramBadRequest(
                    method=SendVideo(chat_id=owner, video=video),
                    message="wrong file identifier",
                )
            ref = video
        if self.unknown:
            raise TimeoutError("external response lost")
        return SimpleNamespace(
            message_id=self.calls,
            video=SimpleNamespace(file_id=ref),
            audio=None,
            document=None,
        )


async def settings(container):
    async with container() as scope:
        config = await scope.get(Runtime)
        config.pipeline_enabled = True
        config.telegram_file_cache_enabled = True
        config.telegram_bot_id = 123
        return config


def gateway(config, telegram):
    bot_config = BotSettings(
        token="123:test",
        service_key=config.service_key,
        artifact_root=config.artifact_root,
    )
    delivery = DocumentDelivery(
        SharedArtifactReader(bot_config), TelegramClient(telegram)
    )
    return BotGateway(delivery, None, bot_config, None)


async def admit(container, key, owner=123, url=URL):
    async with container() as scope:
        job = await (await scope.get(Commands)).admit(owner, key, url)
        return job


async def prepare(container, job, source):
    token = str(uuid4())
    async with container() as scope:
        worker = await scope.get(Worker)
        worker.transfer.extractor = source
        event = await worker.process(
            job.id, token, queued_delivery=True, fast_only=job.telegram_ready
        )
        assert event is not None
        row = await (await scope.get(Jobs)).get(job.id)
        assert row.status == "delivery_queued"
        assert await (await scope.get(IOutbox)).get(event.id) == event
        return event, token


async def dispatch(container, event):
    async with container() as scope:
        await (await scope.get(DownloadDelivery)).dispatch(event, str(uuid4()))


async def read(container, job):
    async with container() as scope:
        result = await (await scope.get(Jobs)).get(job.id)
        return result


async def test_preparation_does_not_send_and_confirmed_replay_uses_no_artifact(
    container,
):
    config = await settings(container)
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        first = await admit(container, "pipeline:first")
        event, _ = await prepare(container, first, source)
        assert telegram.calls == 0 and source.calls == 1
        await dispatch(container, event)
        assert (await read(container, first)).status == "completed"
        assert telegram.uploads == 1
        second = await admit(container, "pipeline:replay")
        assert second.telegram_ready
        event, token = await prepare(container, second, source)
        assert not (config.artifact_root / f"{second.id}-{token}.dat").exists()
        await dispatch(container, event)
        assert (await read(container, second)).status == "completed"
        assert (
            source.calls == 1
            and telegram.uploads == 1
            and telegram.replays == 1
        )
        from datetime import UTC, datetime, timedelta

        from papilio.infra.db.tools.decorators import transactional

        from src.modules.downloads.interfaces import JobData

        class Candidates:
            def __init__(self, data):
                self.data = data

            @transactional
            async def read(self):
                rows = await self.data.cache_candidates(
                    123,
                    URL,
                    datetime.now(UTC).replace(tzinfo=None)
                    - timedelta(hours=1),
                )
                return rows

        async with container() as scope:
            candidates = await Candidates(await scope.get(JobData)).read()
            assert [row.id for row in candidates] == [first.id]
            references = await scope.get(ITelegramReferences)
            assert not await references.find(456, URL)
            assert not await references.find(123, URL, "v720")


async def test_unknown_reference_send_never_retries(
    container,
):
    config = await settings(container)
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        first = await admit(container, "unknown:first")
        event, _ = await prepare(container, first, source)
        await dispatch(container, event)
        second = await admit(container, "unknown:replay")
        event, _ = await prepare(container, second, source)
        telegram.unknown = True
        await dispatch(container, event)
        assert (await read(container, second)).status == "delivery_unknown"
        calls = telegram.calls
        await dispatch(container, event)
        assert telegram.calls == calls and source.calls == 1


async def test_invalid_reference_stages_one_new_transfer(
    container,
):
    config = await settings(container)
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        first = await admit(container, "invalid:first")
        event, _ = await prepare(container, first, source)
        await dispatch(container, event)
        second = await admit(container, "invalid:replay")
        event, _ = await prepare(container, second, source)
        telegram.invalid = True
        await dispatch(container, event)
        retry = await read(container, second)
        assert retry.status == "queued" and not retry.telegram_ready
        async with container() as scope:
            envelope = await (await scope.get(IOutbox)).get(
                retry.prepare_event_id
            )
            assert envelope.aggregate_id == retry.prepare_event_id
        telegram.invalid = False
        event, _ = await prepare(container, retry, source)
        await dispatch(container, event)
        assert (await read(container, second)).status == "completed"
        assert source.calls == 2 and telegram.uploads == 2


async def test_queued_delivery_cancellation_cannot_send(container):
    config = await settings(container)
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        job = await admit(container, "cancel:queued")
        event, _ = await prepare(container, job, source)
        async with container() as scope:
            assert (
                await (await scope.get(Commands)).cancel(123, job.id)
                == "cancelled"
            )
        await dispatch(container, event)
        assert not telegram.calls
        assert (await read(container, job)).status == "cancelled"


async def test_each_collection_delivery_step_has_an_immutable_envelope(
    container,
):
    from papilio.infra.db.tools.decorators import transactional

    from src.modules.delivery.interfaces import IQueuedDelivery

    await settings(container)
    job = await admit(container, "steps:three")

    class Steps:
        def __init__(self, queued, outbox):
            self.queued, self.outbox = queued, outbox

        @transactional
        async def start(self):
            event = await self.queued.stage(job.id, str(uuid4()), 3, None)
            await self.outbox.add((event,))
            return event

        @transactional
        async def advance(self, event):
            work = await self.queued.resolve(event.aggregate_id)
            token = str(uuid4())
            assert await self.queued.claim(work.id, token)
            assert (
                await self.queued.finish_item(work.id, str(uuid4()), "sent")
                is None
            )
            following = await self.queued.finish_item(work.id, token, "sent")
            if following:
                await self.outbox.add((following,))
            return following

    async with container() as scope:
        steps = Steps(
            await scope.get(IQueuedDelivery), await scope.get(IOutbox)
        )
        first = await steps.start()
        second = await steps.advance(first)
        third = await steps.advance(second)
        assert (
            len({first.aggregate_id, second.aggregate_id, third.aggregate_id})
            == 3
        )
        assert await steps.advance(third) is None
        for event in (first, second, third):
            assert await steps.outbox.get(event.id) == event


async def test_concurrent_public_requests_prepare_once(
    container,
):
    from src.modules.downloads.app.coalescing import TransferCoalescing

    config = await settings(container)
    config.public_coalescing_enabled = True
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    url = "https://vt.tiktok.com/ZS48Un7Ug/"
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        jobs = await asyncio.gather(
            admit(container, "public:one", 123, url),
            admit(container, "public:two", 456, url),
            admit(container, "public:three", 789, url),
        )
        leader = next(job for job in jobs if job.status == "queued")
        followers = tuple(
            job for job in jobs if job.status == "waiting_transfer"
        )
        assert len(followers) == 2
        assert all(job.waiting_for == leader.id for job in followers)
        event, _ = await prepare(container, leader, source)
        await dispatch(container, event)
        async with container() as scope:
            await (await scope.get(TransferCoalescing)).advance(leader.id)
        for follower in followers:
            ready = await read(container, follower)
            assert ready.status == "queued" and ready.telegram_ready
            event, _ = await prepare(container, ready, source)
            await dispatch(container, event)
            assert (await read(container, follower)).status == "completed"
        assert (
            source.calls == 1
            and telegram.uploads == 1
            and telegram.replays == 2
        )


async def test_private_inputs_never_coalesce_between_owners(container):
    config = await settings(container)
    config.public_coalescing_enabled = True
    first, second = await asyncio.gather(
        admit(container, "private:first", 123),
        admit(container, "private:second", 456),
    )
    assert first.status == second.status == "queued"
    follower = await admit(container, "private:same-owner", first.owner_id)
    assert (
        follower.status == "waiting_transfer"
        and follower.waiting_for == first.id
    )


async def test_cancelled_leader_promotes_one_waiter(
    container,
):
    from src.modules.downloads.app.coalescing import TransferCoalescing

    config = await settings(container)
    config.public_coalescing_enabled = True
    url = "https://vt.tiktok.com/ZS48Un7Ug/"
    leader = await admit(container, "promotion:leader", 123, url)
    one = await admit(container, "promotion:one", 456, url)
    two = await admit(container, "promotion:two", 789, url)
    async with container() as scope:
        assert (
            await (await scope.get(Commands)).cancel(
                leader.owner_id, leader.id
            )
            == "cancelled"
        )
        await (await scope.get(TransferCoalescing)).recover()
        await (await scope.get(TransferCoalescing)).advance(one.id)
    rows = (await read(container, one), await read(container, two))
    promoted = next(row for row in rows if row.status == "queued")
    waiting = next(row for row in rows if row.status == "waiting_transfer")
    assert not promoted.telegram_ready and waiting.waiting_for == promoted.id


async def test_personal_playlist_advances_one_member_between_other_downloads(
    container,
):
    from src.modules.billing.interfaces import Quotas
    from src.modules.downloads.app.spotify_collections import (
        SpotifyCollections,
    )
    from src.modules.downloads.domain.messages import (
        advance_message,
        member_id,
    )
    from src.modules.downloads.domain.records import PlaylistInput

    config = await settings(container)
    config.fair_playlists_enabled = True
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    urls = tuple(
        f"https://www.youtube.com/watch?v={str(i).zfill(11)}&token=private"
        for i in range(3)
    )
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        async with container() as scope:
            before = await (await scope.get(Quotas)).usage(123)
            root = await (await scope.get(Commands)).admit_playlist(
                123,
                "fair:root",
                PlaylistInput(str(uuid4()), "My videos", 1, urls),
            )
            assert (
                root.status == "planning"
                and root.collection_kind == "personal"
            )
            await (await scope.get(SpotifyCollections)).advance(root.id)
        for index in range(3):
            async with container() as scope:
                data = await scope.get(Jobs)
                child = await data.get(member_id(root.id, index))
                assert (
                    child.status == "queued" and child.parent_position == index
                )
                assert await data.get(member_id(root.id, index + 1)) is None
            event, _ = await prepare(container, child, source)
            await dispatch(container, event)
            child = await read(container, child)
            if index == 0:
                independent = await admit(container, "fair:independent", 456)
                event, _ = await prepare(container, independent, source)
                await dispatch(container, event)
                assert (
                    await read(container, independent)
                ).status == "completed"
                assert (await read(container, root)).status == "planning"
            async with container() as scope:
                await (await scope.get(SpotifyCollections)).advance(
                    advance_message(child).id
                )
        completed = await read(container, root)
        assert completed.status == "completed" and completed.sent_items == 3
        assert completed.completed_items == 3 and completed.bytes == 3 * len(
            b"controlled-external-source-video"
        )
        async with container() as scope:
            after = await (await scope.get(Quotas)).usage(123)
            assert after["consumed"] - before["consumed"] == completed.bytes


@pytest.mark.skipif(
    os.environ.get("PD_RUN_CAPACITY_BENCHMARK") != "1",
    reason="Opt-in measured cache load; not a live provider benchmark",
)
async def test_cache_lookup_capacity_with_5000_distinct_users(
    container, tmp_path
):
    import json
    import statistics
    import time

    config = await settings(container)
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    url = "https://vt.tiktok.com/ZS48Un7Ug/"
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        job = await admit(container, "capacity:seed", 123, url)
        event, _ = await prepare(container, job, source)
        await dispatch(container, event)
        slots = asyncio.Semaphore(25)
        durations, lag = [], []
        stopping = asyncio.Event()

        async def heartbeat():
            target = time.monotonic() + 0.02
            while not stopping.is_set():
                await asyncio.sleep(max(0, target - time.monotonic()))
                lag.append(max(0, time.monotonic() - target))
                target = time.monotonic() + 0.02

        async def lookup(owner):
            async with slots:
                started = time.monotonic()
                async with container() as scope:
                    found = await (
                        await scope.get(ITelegramReferences)
                    ).available(owner, url)
                durations.append(time.monotonic() - started)
                return found

        ticker = asyncio.create_task(heartbeat())
        started = time.monotonic()
        try:
            hits = await asyncio.gather(
                *(lookup(10_000 + i) for i in range(5000))
            )
        finally:
            stopping.set()
            await ticker
        elapsed = time.monotonic() - started
        durations.sort()
        lag.sort()
        result = dict(
            scope="local MySQL reference lookups; source and Telegram doubled",
            requests=len(hits),
            hits=sum(hits),
            concurrency=25,
            seconds=elapsed,
            requests_per_second=len(hits) / elapsed,
            lookup_p50_ms=statistics.median(durations) * 1000,
            lookup_p95_ms=durations[int(len(durations) * 0.95)] * 1000,
            lookup_p99_ms=durations[int(len(durations) * 0.99)] * 1000,
            event_loop_p95_ms=lag[int(len(lag) * 0.95)] * 1000,
            event_loop_max_ms=max(lag) * 1000,
        )
        (tmp_path / "cache-capacity.json").write_text(
            json.dumps(result, indent=2)
        )
        assert all(hits) and source.calls == telegram.uploads == 1


async def test_saturated_transfer_queue_keeps_bounded_confirmed_reference_lane(
    container,
):
    from src.modules.downloads.domain.records import Rejected

    config = await settings(container)
    source = SourceEngineDouble(config.artifact_root)
    telegram = TelegramDouble()
    url = "https://vt.tiktok.com/ZS48Un7Ug/"
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        seed = await admit(container, "lanes:seed", 123, url)
        event, _ = await prepare(container, seed, source)
        await dispatch(container, event)
        for index in range(config.queue_capacity):
            await admit(
                container,
                "lanes:materialized",
                10000 + index,
                f"https://example.com/{index}.mp4",
            )
        with pytest.raises(Rejected, match="busy"):
            await admit(container, "lanes:full", 20000, URL)
        # A public hint alone cannot turn a fresh input into a reference job.
        with pytest.raises(Rejected, match="busy"):
            await admit(
                container,
                "lanes:uncached",
                20001,
                "https://vt.tiktok.com/uncached/",
            )
        # One owner already has a fresh job; its first cached job is allowed,
        # but changing lanes cannot bypass the two-job ownership limit.
        owned = await admit(container, "lanes:owned-reference", 10000, url)
        assert owned.telegram_ready
        with pytest.raises(Rejected, match="busy"):
            await admit(container, "lanes:owner-full", 10000, url)

        async def reference(owner):
            return await admit(container, "lanes:reference", owner, url)

        candidates = await asyncio.gather(
            *(reference(30000 + i) for i in range(config.queue_capacity + 5)),
            return_exceptions=True,
        )
        cached = [job for job in candidates if not isinstance(job, Exception)]
        assert len(cached) == config.queue_capacity - 1
        assert all(job.telegram_ready for job in cached)
        assert all(
            isinstance(job, Rejected) and str(job) == "busy"
            for job in candidates
            if isinstance(job, Exception)
        )
        event, _ = await prepare(container, cached[0], source)
        await dispatch(container, event)
        assert source.calls == telegram.uploads == 1
        assert telegram.replays == 1
        replacement = await admit(container, "lanes:replacement", 40000, url)
        assert replacement.telegram_ready
        # Completing a fast receipt must not free a materialized transfer slot.
        with pytest.raises(Rejected, match="busy"):
            await admit(container, "lanes:still-full", 50000, URL)


async def test_shared_members_of_two_personal_playlists_prepare_only_once(
    container,
):
    from src.modules.billing.interfaces import Quotas
    from src.modules.downloads.app.coalescing import TransferCoalescing
    from src.modules.downloads.app.spotify_collections import (
        SpotifyCollections,
    )
    from src.modules.downloads.domain.messages import (
        advance_message,
        member_id,
    )
    from src.modules.downloads.domain.records import PlaylistInput

    config = await settings(container)
    config.fair_playlists_enabled = config.public_coalescing_enabled = True
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    shared = "https://vt.tiktok.com/ZS48Un7Ug/"
    roots = []
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        for owner in (123, 456):
            async with container() as scope:
                root = await (await scope.get(Commands)).admit_playlist(
                    owner,
                    f"overlap:{owner}",
                    PlaylistInput(
                        str(uuid4()),
                        "Videos",
                        1,
                        (
                            shared,
                            f"https://www.youtube.com/watch?v={str(owner).zfill(11)}&token=private",
                        ),
                    ),
                )
                await (await scope.get(SpotifyCollections)).advance(root.id)
                roots.append(root)
        children = []
        for root in roots:
            async with container() as scope:
                child = await (await scope.get(Jobs)).get(
                    member_id(root.id, 0)
                )
                children.append(child)
        first, second = children
        assert first.status == "queued"
        assert (
            second.status == "waiting_transfer"
            and second.waiting_for == first.id
        )
        event, _ = await prepare(container, first, source)
        await dispatch(container, event)
        async with container() as scope:
            await (await scope.get(TransferCoalescing)).advance(first.id)
        second = await read(container, second)
        assert second.telegram_ready and second.status == "queued"
        event, _ = await prepare(container, second, source)
        await dispatch(container, event)
        assert source.calls == telegram.uploads == telegram.replays == 1
        for root, child in zip(roots, children, strict=True):
            child = await read(container, child)
            async with container() as scope:
                await (await scope.get(SpotifyCollections)).advance(
                    advance_message(child).id
                )
                remaining = await (await scope.get(Jobs)).get(
                    member_id(root.id, 1)
                )
            event, _ = await prepare(container, remaining, source)
            await dispatch(container, event)
            remaining = await read(container, remaining)
            async with container() as scope:
                await (await scope.get(SpotifyCollections)).advance(
                    advance_message(remaining).id
                )
                usage = await (await scope.get(Quotas)).usage(root.owner_id)
                assert usage["consumed"] == 2 * len(
                    b"controlled-external-source-video"
                )
            assert (await read(container, root)).status == "completed"


async def test_waiter_recovery_advances_past_a_full_hundred_member_batch(
    container,
):
    from datetime import datetime

    from papilio.infra.db.tools.decorators import transactional
    from sqlalchemy import update

    from src.modules.downloads.app.coalescing import TransferCoalescing
    from src.modules.downloads.infra.mysql import JobRepository
    from src.modules.downloads.infra.tables import DownloadJobTable

    config = await settings(container)
    config.public_coalescing_enabled = True
    config.queue_capacity = 250
    url = "https://vt.tiktok.com/ZS48Un7Ug/"
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        leader = await admit(container, "batch:leader", 123, url)
        slots = asyncio.Semaphore(10)

        async def follower(index):
            async with slots:
                job = await admit(
                    container, f"batch:{index}", 10_000 + index, url
                )
                return job

        followers = await asyncio.gather(*(follower(i) for i in range(205)))
        assert all(row.status == "waiting_transfer" for row in followers)
        event, _ = await prepare(container, leader, source)
        await dispatch(container, event)
        async with container() as scope:
            await (await scope.get(TransferCoalescing)).advance(leader.id)

        class OrderFixture:
            def __init__(self, repo):
                self.repo = repo

            @transactional
            async def newest(self, id):
                # Controlled native DB fixture: lexical UUID order must not
                # determine which dependency becomes the recovery cursor.
                await self.repo.uow.execute(
                    update(DownloadJobTable)
                    .where(DownloadJobTable.id == id)
                    .values(created_at=datetime(2050, 1, 1))
                )

            @transactional
            async def waiting(self):
                rows = await self.repo.followers(leader.id)
                return rows

            @transactional
            async def triggers(self):
                rows = await self.repo.waiting_leaders()
                return rows

            @transactional
            async def snapshot(self):
                rows = await self.repo.by_ids(
                    tuple(row.id for row in followers)
                )
                return rows

        async with container() as scope:
            fixture = OrderFixture(await scope.get(JobRepository))
            remaining = tuple(
                row
                for row in await fixture.snapshot()
                if row.status == "waiting_transfer"
            )
            assert len(remaining) == 105
            lexical_first = min(row.id for row in remaining)
            await fixture.newest(lexical_first)
            trigger = (await fixture.triggers())[0]
            expected = (await fixture.waiting())[0].id
            assert trigger == expected and trigger != lexical_first
            await (await scope.get(TransferCoalescing)).advance(trigger)
            assert (
                await (await scope.get(Jobs)).get(trigger)
            ).status == "queued"
            next_trigger = (await fixture.triggers())[0]
            assert next_trigger != trigger
            await (await scope.get(TransferCoalescing)).advance(next_trigger)
            assert not await fixture.triggers()
        assert source.calls == telegram.uploads == 1


async def test_legacy_manifest_is_never_replayed_as_finished_media(container):
    from papilio.infra.db.transaction import transaction
    from papilio.infra.db.uow import MySQLUnitOfWork
    from sqlalchemy import update
    from sqlmodel import col

    from src.modules.delivery.infra.tables import TelegramFileTable
    from src.modules.downloads.app.cached import CachedDownloads
    from src.modules.downloads.infra.tables import DownloadJobTable

    config = await settings(container)
    source, telegram = (
        SourceEngineDouble(config.artifact_root),
        TelegramDouble(),
    )
    async with TestClient(TestServer(gateway(config, telegram).app)) as server:
        config.gateway_url = str(server.make_url("")).rstrip("/")
        first = await admit(container, "manifest:legacy")
        event, _ = await prepare(container, first, source)
        await dispatch(container, event)
        async with container() as scope:
            uow = await scope.get(MySQLUnitOfWork)
            async with transaction():
                await uow.execute(
                    update(TelegramFileTable)
                    .where(col(TelegramFileTable.job_id) == first.id)
                    .values(filename="video.m3u8")
                )
                await uow.execute(
                    update(DownloadJobTable)
                    .where(col(DownloadJobTable.id) == first.id)
                    .values(filename="video.m3u8")
                )
            references = await scope.get(ITelegramReferences)
            assert not await references.available(123, URL)
            assert not await references.find(123, URL)
            cached = await scope.get(CachedDownloads)
            assert not await cached._candidates(123, URL, None)
        second = await admit(container, "manifest:retry")
        assert not second.telegram_ready
