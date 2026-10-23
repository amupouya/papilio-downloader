from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from aiogram.types import CallbackQuery, Chat, Message

from downloader_bot.routers.downloads import Updates
from downloader_contracts.api import JobView
from downloader_contracts.quality import DownloadProfile


async def test_selected_audio_profile_reaches_admission_from_owned_card():
    values = {}

    async def update(**kwargs):
        values.update(kwargs)

    state = SimpleNamespace(
        clear=AsyncMock(),
        update_data=update,
        get_data=AsyncMock(return_value=values),
    )
    bot = AsyncMock(
        return_value=Message(
            message_id=11,
            date=datetime.now(UTC),
            chat=Chat(id=123, type="private"),
        )
    )
    message = Message(
        message_id=10,
        date=datetime.now(UTC),
        chat=Chat(id=123, type="private"),
        from_user={"id": 123, "is_bot": False, "first_name": "Owner"},
        text="https://www.youtube.com/watch?v=BaW_jenozKc",
    ).as_(bot)
    requests = SimpleNamespace(
        submit=AsyncMock(return_value=JobView(id=uuid4(), status="queued"))
    )
    updates = Updates(requests, SimpleNamespace())
    await updates.link(message, state)
    requests.submit.assert_not_awaited()
    pending = Message(
        message_id=11,
        date=datetime.now(UTC),
        chat=Chat(id=123, type="private"),
    )
    pending = pending.as_(bot)
    callback = CallbackQuery(
        id="click",
        from_user=message.from_user,
        chat_instance="test",
        data=f"dlq:{values['nonce']}:a320",
        message=pending,
    ).as_(bot)
    await updates.select(callback, state)
    requests.submit.assert_awaited_once_with(
        123, 10, message.text, 11, DownloadProfile.AUDIO_320
    )
    requests.submit.reset_mock()
    callback = callback.model_copy(update={"data": "dlq:expired:a128"}).as_(
        bot
    )
    await updates.select(callback, state)
    requests.submit.assert_not_awaited()
