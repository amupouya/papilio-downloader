from asyncio import Event, wait_for
from datetime import UTC, datetime

import pytest
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ChatType
from aiogram.methods import SendMessageDraft
from aiogram.types import Chat, Message

from src.apps.telegram_ui.interaction.tg.drafts import DownloadDraft

pytestmark = pytest.mark.unit


async def test_only_slow_private_new_replies_show_a_native_draft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called = Event()
    drafts: list[SendMessageDraft] = []
    session = AiohttpSession()

    async def send(
        bot: Bot, method: SendMessageDraft, timeout: int | None = None
    ) -> bool:
        drafts.append(method)
        called.set()
        return True

    monkeypatch.setattr(session, "make_request", send)
    monkeypatch.setattr(DownloadDraft, "delay_seconds", 0.01)
    bot = Bot("123456:test-token", session=session)
    message = Message(
        message_id=3,
        date=datetime.now(UTC),
        chat=Chat(id=9050, type=ChatType.PRIVATE),
    ).as_(bot)

    async with DownloadDraft.during(message, 31, enabled=True):
        pass
    async with DownloadDraft.during(message, 32, enabled=False):
        with pytest.raises(TimeoutError):
            await wait_for(called.wait(), timeout=0.03)
    async with DownloadDraft.during(message, 33, enabled=True):
        await wait_for(called.wait(), timeout=1)

    assert [(draft.chat_id, draft.draft_id) for draft in drafts] == [
        (9050, 33)
    ]
