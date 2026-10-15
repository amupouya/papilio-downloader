"""User choices persist through native HTTP, DI and isolated MySQL scopes."""

import pytest

pytestmark = pytest.mark.integration


async def test_preferences_are_optional_private_and_persisted(client):
    initial = await client.get("/internal/preferences/123")
    assert initial.status_code == 200
    assert initial.json() == {
        "mode": "auto",
        "max_height": None,
        "configured": False,
    }
    saved = await client.put(
        "/internal/preferences/123", json={"mode": "audio", "max_height": 720}
    )
    assert saved.status_code == 200
    assert saved.json() == {
        "mode": "audio",
        "max_height": 720,
        "configured": True,
    }
    fresh = await client.get("/internal/preferences/123")
    assert fresh.json() == saved.json()
    other = await client.get("/internal/preferences/456")
    assert other.json()["configured"] is False
    rejected = await client.put(
        "/internal/preferences/123", json={"mode": "video", "max_height": 9999}
    )
    assert rejected.status_code == 422
    unchanged = await client.get("/internal/preferences/123")
    assert unchanged.json() == saved.json()


async def test_preferences_cannot_update_owner_and_defaults_are_explicit(
    client,
):
    denied = await client.put(
        "/internal/preferences/123",
        headers={"X-Service-Key": "wrong"},
        json={"mode": "video", "max_height": 480},
    )
    assert denied.status_code == 401
    saved = await client.put(
        "/internal/preferences/123",
        json={"mode": "video", "max_height": 480, "owner_id": 456},
    )
    assert saved.status_code == 200
    other = await client.get("/internal/preferences/456")
    assert other.json()["configured"] is False
    cleared = await client.put(
        "/internal/preferences/123", json={"mode": "auto", "max_height": None}
    )
    assert cleared.json() == {
        "mode": "auto",
        "max_height": None,
        "configured": True,
    }


async def test_concurrent_mode_and_quality_changes_preserve_both_choices(
    client,
):
    import asyncio

    mode, quality = await asyncio.gather(
        client.patch("/internal/preferences/123/mode", json={"mode": "audio"}),
        client.patch(
            "/internal/preferences/123/quality", json={"max_height": 720}
        ),
    )
    assert mode.status_code == quality.status_code == 200
    fresh = await client.get("/internal/preferences/123")
    assert fresh.json() == {
        "mode": "audio",
        "max_height": 720,
        "configured": True,
    }
    other = await client.get("/internal/preferences/456")
    assert other.json()["configured"] is False


async def test_bot_settings_preserve_other_fields(
    client,
):
    from aiogram import Bot
    from aiogram.client.session.base import BaseSession
    from aiogram.methods import (
        AnswerCallbackQuery,
        EditMessageMedia,
        EditMessageText,
        GetMe,
        SendMessage,
        SendPhoto,
    )
    from aiogram.types import Message, Update, User
    from pydantic import SecretStr

    from downloader_bot.__main__ import compose
    from downloader_bot.config.settings import BotSettings
    from downloader_bot.infra.backend import Backend

    class TelegramSession(BaseSession):
        def __init__(self):
            super().__init__()
            self.calls = []
            self.messages = []

        async def close(self):
            pass

        async def make_request(self, bot, method, timeout=None):
            self.calls.append(method)
            if isinstance(method, GetMe):
                return User(
                    id=42, is_bot=True, first_name="Test", username="test_bot"
                )
            if isinstance(method, AnswerCallbackQuery):
                return True
            assert isinstance(
                method,
                (SendPhoto, SendMessage, EditMessageMedia, EditMessageText),
            )
            media = getattr(method, "media", None)
            caption = getattr(method, "caption", None) or getattr(
                media, "caption", None
            )
            assert isinstance(method.chat_id, int)
            body = dict(
                message_id=len(self.messages) + 1,
                date=1800000000,
                chat=dict(id=method.chat_id, type="private"),
                caption=caption,
                text=getattr(method, "text", None),
                reply_markup=method.reply_markup,
            )
            if isinstance(method, (SendPhoto, EditMessageMedia)):
                body["photo"] = [
                    dict(
                        file_id="external-test-photo",
                        file_unique_id="test-photo",
                        width=960,
                        height=320,
                    )
                ]
            message = Message.model_validate(body, context={"bot": bot})
            self.messages.append(message)
            return message

        async def stream_content(self, *args, **kwargs):
            raise AssertionError("UI test must not download external media")
            yield b""

    settings = BotSettings(
        token=SecretStr("42:test-token"),
        service_key=SecretStr(client.headers["X-Service-Key"]),
        backend_url="http://test",
    )
    session = TelegramSession()
    bot = Bot(settings.token.get_secret_value(), session=session)
    dispatcher, _ = compose(bot, Backend(client, settings), settings, 42)
    actor = dict(id=123, is_bot=False, first_name="User")
    try:
        start = Update.model_validate(
            dict(
                update_id=1,
                message=dict(
                    message_id=10,
                    date=1800000000,
                    chat=dict(id=123, type="private"),
                    from_user=actor,
                    text="/settings",
                ),
            )
        )
        await dispatcher.feed_update(bot, start)
        screen = session.messages[-1]
        assert "تنظیمات دانلود" in (screen.caption or screen.text or "")
        choice = Update.model_validate(
            dict(
                update_id=2,
                callback_query=dict(
                    id="mode-change",
                    from_user=actor,
                    chat_instance="test",
                    message=screen.model_dump(mode="json"),
                    data="pref:mode:audio",
                ),
            )
        )
        await dispatcher.feed_update(bot, choice)
        second = Update.model_validate(
            dict(
                update_id=3,
                callback_query=dict(
                    id="quality-change",
                    from_user=actor,
                    chat_instance="test",
                    message=session.messages[-1].model_dump(mode="json"),
                    data="pref:quality:720",
                ),
            )
        )
        await dispatcher.feed_update(bot, second)
        actual = await client.get("/internal/preferences/123")
        assert actual.json() == {
            "mode": "audio",
            "max_height": 720,
            "configured": True,
        }
        foreign = Update.model_validate(
            dict(
                update_id=4,
                callback_query=dict(
                    id="foreign-frame",
                    from_user=dict(id=456, is_bot=False, first_name="Other"),
                    chat_instance="test",
                    message=screen.model_dump(mode="json"),
                    data="pref:mode:video",
                ),
            )
        )
        await dispatcher.feed_update(bot, foreign)
        unchanged = await client.get("/internal/preferences/456")
        assert not unchanged.json()["configured"]
    finally:
        await dispatcher.storage.close()
        await bot.session.close()
