import pytest
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.db.uow import MySQLUnitOfWork
from sqlalchemy import update

from downloader_contracts.quality import DownloadProfile
from src.modules.downloads.app.cached import CachedDownloads
from src.modules.downloads.app.commands import Commands
from src.modules.downloads.domain.records import Rejected
from src.modules.downloads.infra.tables import DownloadJobTable
from src.modules.downloads.interfaces import JobData
from tests.integration.test_native_persistence import container as container

pytestmark = pytest.mark.integration


async def test_profile_is_durable_idempotent_and_owner_bound(container):
    async with container() as scope:
        commands = await scope.get(Commands)
        job = await commands.admit(
            123,
            "quality:1",
            "https://example.com/a.mp4",
            profile=DownloadProfile.VIDEO_720,
        )
        duplicate = await commands.admit(
            123,
            "quality:1",
            "https://example.com/a.mp4",
            profile=DownloadProfile.VIDEO_720,
        )
        assert job.id == duplicate.id
        with pytest.raises(Rejected, match="idempotency_conflict"):
            await commands.admit(
                123,
                "quality:1",
                "https://example.com/a.mp4",
                profile=DownloadProfile.AUDIO_128,
            )
    async with container() as scope:
        saved = await (await scope.get(JobData)).get(job.id)
        assert saved.profile == "v720"


async def test_cached_variant_cannot_return_video_for_audio(container):
    async with container() as scope:
        commands = await scope.get(Commands)
        job = await commands.admit(
            123,
            "quality:cache",
            "https://example.com/a.mp4",
            profile=DownloadProfile.VIDEO_720,
        )

        @transactional
        async def delivered():
            uow = await scope.get(MySQLUnitOfWork)
            await uow.execute(
                update(DownloadJobTable)
                .where(DownloadJobTable.id == job.id)
                .values(
                    status="completed", receipt=77, bytes=100, token="a" * 36
                )
            )

        await delivered()
    async with container() as scope:
        cache = await scope.get(CachedDownloads)
        assert not await cache._candidates(123, job.url, None, "a128")
        assert not await cache._candidates(456, job.url, None, "v720")
        matches = await cache._candidates(123, job.url, None, "v720")
        assert len(matches) == 1 and matches[0][0].id == job.id

    async with container() as scope:
        commands = await scope.get(Commands)
        replay = await commands.replay(123, job.id, "replay:quality")
        assert replay.profile == "v720"
        duplicate = await commands.replay(123, job.id, "replay:quality")
        assert duplicate.id == replay.id


@pytest.mark.parametrize(
    "url",
    [
        "https://soundcloud.com/forss/flickermood",
        "https://open.spotify.com/track/abc",
        "https://example.com/song.mp3",
        "https://example.com/photo.jpg",
    ],
)
async def test_incompatible_profile_never_creates_a_job(container, url):
    async with container() as scope:
        commands = await scope.get(Commands)
        with pytest.raises(Rejected, match="invalid_request"):
            await commands.admit(
                123, "invalid:media", url, profile=DownloadProfile.VIDEO_720
            )
    async with container() as scope:
        assert (
            await (await scope.get(JobData)).by_key(123, "invalid:media")
            is None
        )


async def test_legacy_accepted_audio_intent_remains_idempotent(container):
    url = "https://soundcloud.com/forss/flickermood"
    async with container() as scope:
        job = await (await scope.get(Commands)).admit(123, "legacy:audio", url)

        @transactional
        async def legacy_profile():
            await (await scope.get(MySQLUnitOfWork)).execute(
                update(DownloadJobTable)
                .where(DownloadJobTable.id == job.id)
                .values(profile="v720")
            )

        await legacy_profile()
    async with container() as scope:
        commands = await scope.get(Commands)
        retried = await commands.admit(
            123, "legacy:audio", url, profile=DownloadProfile.VIDEO_720
        )
        assert retried.id == job.id and retried.profile == "v720"
        with pytest.raises(Rejected, match="invalid_request"):
            await commands.admit(
                123, "new:audio", url, profile=DownloadProfile.VIDEO_720
            )
