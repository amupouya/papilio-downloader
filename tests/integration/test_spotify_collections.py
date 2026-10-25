from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from src.modules.downloads.app.commands import Commands
from src.modules.downloads.app.spotify_collections import SpotifyCollections
from src.modules.downloads.interfaces import JobData
from src.modules.messaging.outbox.public import IOutbox
from src.modules.sources.domain.catalogue import Track, TrackCollection
from src.modules.sources.interfaces import ISourceCatalogue

pytestmark = pytest.mark.integration


async def test_spotify_collection_snapshots_more_than_fifty_members(container):
    async with container() as scope:
        commands = await scope.get(Commands)
        root = await commands.admit(
            123, str(uuid4()), "https://open.spotify.com/playlist/" + "a" * 22
        )
        assert root.status == "planning"
        catalogue = AsyncMock(spec=ISourceCatalogue)
        catalogue.collection.return_value = TrackCollection(
            "Complete playlist",
            tuple(
                Track(
                    "Track " + str(i),
                    ("Artist",),
                    120,
                    "https://open.spotify.com/track/" + str(i).zfill(22),
                )
                for i in range(101)
            ),
        )
        app = await scope.get(SpotifyCollections)
        app.catalogue = catalogue
        await app.advance(root.id)
        data = await scope.get(JobData)
        current = await data.get(root.id)
        assert current.playlist is not None
        assert len(current.playlist.urls) == 101
        assert current.total_items == 101
        child = await data.get(app.member_id(root.id, 0))
        assert (
            child and child.parent_id == root.id and child.status == "queued"
        )
        # Redelivery of the plan event must not admit or reserve another child.
        await app.advance(root.id)
        assert (await data.get(root.id)).completed_items == 0


async def test_spotify_track_does_not_reserve_or_charge_account_quota(
    container,
):
    from src.modules.billing.interfaces import Quotas

    async with container() as scope:
        commands = await scope.get(Commands)
        quotas = await scope.get(Quotas)
        before = await quotas.usage(123)
        job = await commands.admit(
            123, str(uuid4()), "https://open.spotify.com/track/" + "a" * 22
        )
        assert await quotas.usage(123) == before
        await quotas.record_delivery(job.id, 12345)
        await quotas.settle(job.id, 12345)
        assert await quotas.usage(123) == before


async def planned(container, count, title="All tracks"):
    async with container() as scope:
        root = await (await scope.get(Commands)).admit(
            123, str(uuid4()), "https://open.spotify.com/album/" + "a" * 22
        )
        app = await scope.get(SpotifyCollections)
        catalogue = AsyncMock(spec=ISourceCatalogue)
        catalogue.collection.return_value = TrackCollection(
            title,
            tuple(
                Track(
                    "Track",
                    ("Artist",),
                    120,
                    "https://open.spotify.com/track/" + str(i).zfill(22),
                )
                for i in range(count)
            ),
        )
        app.catalogue = catalogue
        await app.advance(root.id)
    return root


async def finish_member(
    scope, root, index, *, status="completed", size=30_000_000
):
    from src.modules.downloads.app.spotify_collections import advance_message
    from src.modules.downloads.app.worker import Worker

    app = await scope.get(SpotifyCollections)
    worker = await scope.get(Worker)
    id, token = app.member_id(root.id, index), str(uuid4())
    assert await worker._claim(id, token)
    assert await worker._progress(id, token, size)
    if status in {"completed", "delivery_unknown"}:
        assert await worker._prepare(id, token, size, "Track.mp3")
    assert await worker.completion.finish(
        id,
        token,
        status,
        None if status == "completed" else "test_failure",
        1000 + index if status == "completed" else None,
        size
        if status == "completed"
        else None
        if status == "delivery_unknown"
        else 0,
    )
    job = await (await scope.get(JobData)).get(id)
    message = advance_message(job)
    await app.advance(message.id)
    return message


async def test_101_tracks_exceed_single_file_budget_without_total_quota(
    container,
):
    from src.modules.billing.interfaces import Quotas

    root = await planned(container, 101)
    async with container() as scope:
        quotas = await scope.get(Quotas)
        before = await quotas.usage(123)
    previous = None
    # Each iteration represents a separate durable worker handoff.
    for index in range(101):
        async with container() as scope:
            message = await finish_member(scope, root, index)
            if previous is not None:
                await (await scope.get(SpotifyCollections)).advance(
                    previous.id
                )
            previous = message
    async with container() as scope:
        data = await scope.get(JobData)
        current = await data.get(root.id)
        assert current.status == "completed"
        assert current.sent_items == current.completed_items == 101
        assert current.bytes == 3_030_000_000
        assert await (await scope.get(Quotas)).usage(123) == before
        assert (
            await data.get(SpotifyCollections.member_id(root.id, 101)) is None
        )


@pytest.mark.parametrize("outcome", ["failed", "delivery_unknown"])
async def test_failure_continues_but_ambiguous_delivery_stops_chain(
    container, outcome
):
    root = await planned(container, 3)
    async with container() as scope:
        await finish_member(scope, root, 0, status=outcome)
        data = await scope.get(JobData)
        current = await data.get(root.id)
        following = await data.get(SpotifyCollections.member_id(root.id, 1))
        if outcome == "delivery_unknown":
            assert current.status == "delivery_unknown"
            assert following is None
        else:
            assert (
                current.status == "planning" and following.status == "queued"
            )
            await finish_member(scope, root, 1)
            await finish_member(scope, root, 2)
            current = await data.get(root.id)
            assert current.status == "partial" and current.sent_items == 2


async def test_root_cancellation_is_owned_and_cancels_queued_member(container):
    from src.modules.downloads.domain.records import Rejected

    root = await planned(container, 2)
    async with container() as scope:
        commands = await scope.get(Commands)
        with pytest.raises(Rejected, match="not_found"):
            await commands.cancel(456, root.id)
        assert await commands.cancel(123, root.id) == "cancelled"
        data = await scope.get(JobData)
        assert (await data.get(root.id)).status == "cancelled"
        assert (
            await data.get(SpotifyCollections.member_id(root.id, 0))
        ).status == "cancelled"
        await (await scope.get(SpotifyCollections)).advance(root.id)
        assert await data.get(SpotifyCollections.member_id(root.id, 1)) is None


async def test_recovery_repairs_ambiguous_child_handoff(container):
    from datetime import datetime, timedelta, timezone

    from papilio.infra.db.tools.decorators import transactional
    from sqlalchemy import update

    from src.modules.downloads.app.spotify_collections import advance_message
    from src.modules.downloads.app.worker import Worker
    from src.modules.downloads.infra.mysql import JobRepository

    root = await planned(container, 2)
    async with container() as scope:
        worker = await scope.get(Worker)
        child_id, token = (
            SpotifyCollections.member_id(root.id, 0),
            str(uuid4()),
        )
        assert await worker._claim(child_id, token)
        assert await worker._progress(child_id, token, 100)
        assert await worker._prepare(child_id, token, 100, "Track.mp3")

        class Expire:
            def __init__(self, repository):
                self.repository = repository

            @transactional
            async def run(self):
                t = self.repository.table
                await self.repository.uow.execute(
                    update(t)
                    .where(t.id == child_id)
                    .values(
                        lease_until=datetime.now(timezone.utc).replace(
                            tzinfo=None
                        )
                        - timedelta(hours=1)
                    )
                )

        await Expire(await scope.get(JobRepository)).run()
        await worker.pending()
        data = await scope.get(JobData)
        child = await data.get(child_id)
        assert child.status == "delivery_unknown"
        message = advance_message(child)
        assert await (await scope.get(IOutbox)).get(message.id) == message
        await (await scope.get(SpotifyCollections)).advance(message.id)
        assert (await data.get(root.id)).status == "delivery_unknown"
        assert await data.get(SpotifyCollections.member_id(root.id, 1)) is None


async def test_concurrent_plan_events_create_one_child(container):
    import asyncio

    async with container() as scope:
        root = await (await scope.get(Commands)).admit(
            123, "concurrent", "https://open.spotify.com/playlist/" + "a" * 22
        )

    async def plan():
        async with container() as scope:
            app = await scope.get(SpotifyCollections)
            app.catalogue = AsyncMock(spec=ISourceCatalogue)
            app.catalogue.collection.return_value = TrackCollection(
                "Snapshot",
                (
                    Track(
                        "Track",
                        ("Artist",),
                        120,
                        "https://open.spotify.com/track/" + "b" * 22,
                    ),
                ),
            )
            await app.advance(root.id)

    await asyncio.gather(plan(), plan())
    async with container() as scope:
        assert (
            await (await scope.get(Commands)).admit(
                123, "concurrent", root.url
            )
        ).id == root.id
        data = await scope.get(JobData)
        child = await data.get(SpotifyCollections.member_id(root.id, 0))
        assert child and child.parent_id == root.id
        assert await data.get(SpotifyCollections.member_id(root.id, 1)) is None


async def test_single_track_album_is_counted_once_in_source_report(container):
    from src.modules.downloads.interfaces import IDownloadQueries

    root = await planned(container, 1)
    async with container() as scope:
        await finish_member(scope, root, 0)
        report = await (await scope.get(IDownloadQueries)).source_report(123)
        assert report.total_files == 1


async def test_long_spotify_title_preserves_snapshot_and_bounds_filename(
    container,
):
    root = await planned(container, 1, title="A" * 200)
    async with container() as scope:
        current = await (await scope.get(JobData)).get(root.id)
        assert current.filename == "A" * 120
        assert current.playlist.title == "A" * 200


async def test_completed_collection_reuses_catalogue_without_network(
    container,
):
    root = await planned(container, 2)
    async with container() as scope:
        await finish_member(scope, root, 0)
        await finish_member(scope, root, 1)
        next_job = await (await scope.get(Commands)).admit(
            123, str(uuid4()), root.url
        )
        app = await scope.get(SpotifyCollections)
        app.catalogue = AsyncMock(spec=ISourceCatalogue)
        app.catalogue.collection.side_effect = AssertionError(
            "cached catalogue must avoid source lookup"
        )
        await app.advance(next_job.id)
        current = await (await scope.get(JobData)).get(next_job.id)
        assert current.total_items == 2
        assert current.playlist.id == next_job.id
        app.catalogue.collection.assert_not_awaited()


@pytest.mark.parametrize("other_owner,cache_seconds", [(456, 86400), (123, 0)])
async def test_catalogue_cache_respects_owner_and_disable_switch(
    container, other_owner, cache_seconds
):
    root = await planned(container, 1)
    async with container() as scope:
        await finish_member(scope, root, 0)
        new = await (await scope.get(Commands)).admit(
            other_owner, str(uuid4()), root.url
        )
        app = await scope.get(SpotifyCollections)
        app.config = app.config.model_copy(
            update={"artifact_cache_seconds": cache_seconds}
        )
        app.catalogue = AsyncMock(spec=ISourceCatalogue)
        app.catalogue.collection.return_value = TrackCollection(
            "Fresh",
            (
                Track(
                    "Track",
                    ("Artist",),
                    120,
                    "https://open.spotify.com/track/" + "b" * 22,
                ),
            ),
        )
        await app.advance(new.id)
        app.catalogue.collection.assert_awaited_once_with(root.url)
        assert (
            await (await scope.get(JobData)).get(new.id)
        ).playlist.title == "Fresh"
