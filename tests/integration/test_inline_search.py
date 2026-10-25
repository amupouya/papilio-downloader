"""Native API/DB search selection behind Telegram's inline update boundary."""

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import AnswerInlineQuery, EditMessageText, SendMessage
from aiogram.types import Message, Update
from pydantic import SecretStr

from downloader_bot.__main__ import compose
from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.backend import Backend
from src.config.settings import load_settings
from tests.integration.test_platform_search import container as container
from tests.integration.test_platform_search import external as external

pytestmark = pytest.mark.integration


class TelegramSearchSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []

    async def close(self):
        pass

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if isinstance(method, AnswerInlineQuery):
            return True
        assert isinstance(method, (SendMessage, EditMessageText))
        return Message.model_validate(
            {
                "message_id": 100 + len(self.calls),
                "date": 0,
                "chat": {"id": method.chat_id, "type": "private"},
                "from": {"id": 42, "is_bot": True, "first_name": "Papilio"},
                "text": method.text,
                "reply_markup": method.reply_markup,
            }
        ).as_(bot)

    async def stream_content(self, *args, **kwargs):
        yield b""


async def test_inline_select_keeps_owner_check_and_existing_quality(
    client, external
):
    session = TelegramSearchSession()
    bot = Bot("42:test", session=session)
    config = BotSettings(
        token=SecretStr("42:test"),
        service_key=load_settings().downloader.service_key,
        backend_url="http://test",
    )
    dispatcher, _ = compose(
        bot,
        Backend(client, config),
        config,
        42,
        inline_enabled=True,
        username="test_bot",
    )
    user = {"id": 123, "is_bot": False, "first_name": "Owner"}
    try:
        await dispatcher.feed_update(
            bot,
            Update.model_validate(
                {
                    "update_id": 1,
                    "inline_query": {
                        "id": "real-update-shape",
                        "from": user,
                        "query": "yt Daft Punk",
                        "offset": "",
                        "chat_type": "sender",
                    },
                }
            ),
        )
        answer = session.calls[-1]
        assert isinstance(answer, AnswerInlineQuery) and answer.is_personal
        assert len(answer.results) == 5
        assert answer.results[0].thumbnail_url.startswith(
            "https://i.ytimg.com/"
        )
        token = (
            answer.results[0]
            .reply_markup.inline_keyboard[0][0]
            .url.split("start=")[1]
        )
        await dispatcher.feed_update(
            bot,
            Update.model_validate(
                {
                    "update_id": 2,
                    "message": {
                        "message_id": 2,
                        "date": 0,
                        "chat": {"id": 123, "type": "private"},
                        "from": user,
                        "text": "/start " + token,
                    },
                }
            ),
        )
        quality = session.calls[-1]
        assert isinstance(quality, SendMessage)
        buttons = [
            button.callback_data
            for row in quality.reply_markup.inline_keyboard
            for button in row
        ]
        assert any(value and value.endswith(":v720") for value in buttons)
        assert any(value and value.endswith(":a192") for value in buttons)
        await dispatcher.feed_update(
            bot,
            Update.model_validate(
                {
                    "update_id": 3,
                    "message": {
                        "message_id": 3,
                        "date": 0,
                        "chat": {"id": 456, "type": "private"},
                        "from": {**user, "id": 456},
                        "text": "/start " + token,
                    },
                }
            ),
        )
        assert "منقضی" in session.calls[-1].text
        assert len(external) == 1
    finally:
        await dispatcher.storage.close()
        await bot.session.close()
