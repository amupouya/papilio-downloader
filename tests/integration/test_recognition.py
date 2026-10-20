from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.music import MusicTrack
from src.modules.messaging.inbox.interfaces import IInbox, InboxData
from src.modules.recognition.app.worker import RecognitionWorker
from src.modules.recognition.domain.records import GROUP, RecognitionRejected
from src.modules.recognition.interfaces import IRecognition
from src.modules.recognition.tasks.schedulers import RecognizeAudioTask
from tests.integration.test_native_persistence import container as container

pytestmark = pytest.mark.integration


class AdvancedInboxClock:
    def __init__(self, data: InboxData):
        self.data = data

    @transactional
    async def replace(self, id: str, token: str):
        now = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(
            days=1
        )
        assert await self.data.claim(
            id, GROUP, token, now, now + timedelta(minutes=5)
        )


async def test_recognition_admission_is_idempotent_and_owner_checked(
    container,
):
    async with container() as scope:
        recognition = await scope.get(IRecognition)
        first = await recognition.create(
            123, "recognize-once", "https://example.com/music.mp4", 88
        )
        repeated = await recognition.create(
            123, "recognize-once", "https://example.com/music.mp4", 88
        )
        assert first.id == repeated.id and first.status_message_id == 88
        with pytest.raises(RecognitionRejected, match="idempotency_conflict"):
            await recognition.create(
                123, "recognize-once", "https://example.com/other.mp4"
            )
        with pytest.raises(RecognitionRejected, match="not_found"):
            await recognition.get(456, first.id)
        with pytest.raises(RecognitionRejected, match="recognition_busy"):
            await recognition.create(
                123, "second", "https://example.com/other.mp4"
            )


async def test_stale_recognition_attempt_cannot_replace_a_new_result(
    container,
):
    async with container() as scope:
        recognition = await scope.get(IRecognition)
        value = await recognition.create(
            123, "recognize-tokens", "https://example.com/music.mp4"
        )
        worker = await scope.get(RecognitionWorker)
        stale = await (await scope.get(IInbox)).begin(value.id, GROUP)
        assert stale is not None
        current = str(uuid4())
        await worker._claim(value.id, stale)
        await AdvancedInboxClock(await scope.get(InboxData)).replace(
            value.id, current
        )
        await worker._claim(value.id, current)
        with pytest.raises(
            RecognitionRejected, match="stale_recognition_attempt"
        ):
            await worker._claim(value.id, stale)
        track = MusicTrack(
            title="Song", artist="Singer", provider="test", provider_id="1"
        )
        with pytest.raises(
            RecognitionRejected, match="stale_recognition_attempt"
        ):
            await worker._finish(value.id, stale, track, None)
        await worker._finish(value.id, current, track, None)
        stored = await recognition.get(123, value.id)
        assert stored.status == "matched" and stored.track == track


async def test_source_discovery_is_durable_and_consumed_once(container):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    async with container() as scope:
        recognition = await scope.get(IRecognition)
        value = await recognition.search_sources(
            123, "find-full-recording", "Singer Song", 90
        )
        worker = await scope.get(RecognitionWorker)
        track = MusicTrack(
            title="Song",
            artist="Singer",
            provider="soundcloud",
            provider_id="1",
            url="https://soundcloud.com/artist/song",
        )
        catalogue = AsyncMock(return_value=[track])
        worker.catalogue = SimpleNamespace(search_music=catalogue)
        worker.notices = SimpleNamespace(recognition_result=AsyncMock())
        task = await scope.get(RecognizeAudioTask)
        await task.run(value.id)
        await task.run(value.id)
        stored = await recognition.get(123, value.id)
        assert stored.status == "matched" and stored.matches == (track,)
        assert catalogue.await_count == 1


async def test_uploaded_request_rejects_changed_content_for_the_same_key(
    client,
):
    first = await client.post(
        "/internal/recognition/123/upload",
        params={"key": "same-upload"},
        content=b"sample-one",
    )
    assert first.status_code == 200
    repeated = await client.post(
        "/internal/recognition/123/upload",
        params={"key": "same-upload"},
        content=b"sample-one",
    )
    assert (
        repeated.status_code == 200
        and repeated.json()["id"] == first.json()["id"]
    )
    changed = await client.post(
        "/internal/recognition/123/upload",
        params={"key": "same-upload"},
        content=b"sample-two",
    )
    assert changed.status_code == 409
    foreign = await client.get(
        f"/internal/recognition/456/{first.json()['id']}"
    )
    assert foreign.status_code == 404
