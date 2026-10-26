"""Native DB/HTTP verification with an external metadata double."""

import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from papilio.infra.db.transaction import transaction
from papilio.infra.db.uow import MySQLUnitOfWork
from sqlalchemy import update
from sqlmodel import col

from downloader_contracts.search import SearchResult, SourceSearchPage
from src.modules.discovery.infra.tables import SearchPageTable
from src.modules.sources.infra.search_http import SearchEngineClient
from tests.integration.test_native_persistence import (
    container as native_container,
)

container = native_container
pytestmark = pytest.mark.integration


@pytest.fixture
def external(monkeypatch):
    calls = []

    async def search(self, request):
        assert not MySQLUnitOfWork.current().in_transaction
        calls.append(request)
        start = 12 if request.continuation else 0
        return SourceSearchPage(
            results=[
                SearchResult(
                    id=str(i),
                    title=f"Song {i}",
                    cover_url=f"https://i.ytimg.com/vi/abcdefgh{i:03}/hqdefault.jpg",
                    webpage_url=f"https://www.youtube.com/watch?v=abcdefgh{i:03}",
                )
                for i in range(start, start + 12)
            ],
            continuation=None if start else {"next": "private-visitor"},
        )

    monkeypatch.setattr(SearchEngineClient, "page", search)
    return calls


async def test_native_search_cache_pagination_selection_and_ownership(
    client, external
):
    first = await client.post(
        "/internal/search/123",
        json={"platform": "youtube", "query": "Daft Punk"},
    )
    assert first.status_code == 200, first.text
    page = first.json()
    id = page["id"]
    assert page["results"][0]["title"] == "Song 0" and page["has_next"]
    assert "private-visitor" not in first.text
    repeated = await client.post(
        "/internal/search/123",
        json={"platform": "youtube", "query": "Daft Punk"},
    )
    assert repeated.json()["id"] == id and len(external) == 1
    second = await client.get(
        f"/internal/search/123/{id}", params={"offset": 5}
    )
    assert (
        second.json()["results"][0]["title"] == "Song 5" and len(external) == 1
    )
    selected = await client.get(f"/internal/search/123/{id}/selection/6")
    assert selected.json()["title"] == "Song 6"
    for suffix in ["", "/selection/0"]:
        denied = await client.get(f"/internal/search/456/{id}{suffix}")
        assert (
            denied.status_code == 400
            and denied.json()["error"]["message"] == "search_expired"
        )
    denied = await client.get(
        f"/internal/search/123/{id}", headers={"X-Service-Key": "wrong"}
    )
    assert denied.status_code == 401
    unsupported = await client.post(
        "/internal/search/123", json={"platform": "spotify", "query": "test"}
    )
    assert unsupported.status_code == 422
    a, b = await asyncio.gather(
        *[
            client.get(f"/internal/search/123/{id}", params={"offset": 15})
            for _ in range(2)
        ]
    )
    assert a.status_code == b.status_code == 200, (a.text, b.text)
    assert a.json()["id"] == b.json()["id"] != id
    assert a.json()["results"][0]["title"] == "Song 12"
    previous = await client.get(
        f"/internal/search/123/{id}", params={"offset": -1}
    )
    assert previous.json()["offset"] == 10


async def test_native_expired_results_cannot_be_selected(
    client, container, external
):
    first = await client.post(
        "/internal/search/123", json={"platform": "youtube", "query": "test"}
    )
    id = first.json()["id"]
    async with container() as scope:
        uow = await scope.get(MySQLUnitOfWork)
        async with transaction():
            await uow.execute(
                update(SearchPageTable)
                .where(col(SearchPageTable.id) == id)
                .values(
                    expires_at=datetime.now(timezone.utc)
                    - timedelta(seconds=1)
                )
            )
    denied = await client.get(f"/internal/search/123/{id}/selection/0")
    assert (
        denied.status_code == 400
        and denied.json()["error"]["message"] == "search_expired"
    )


async def test_bot_search_selection_reuses_the_existing_quality_flow(
    client, external
):
    from aiogram import Bot
    from aiogram.client.session.base import BaseSession
    from aiogram.methods import (
        AnswerCallbackQuery,
        EditMessageText,
        SendMessage,
    )
    from aiogram.types import Message, Update
    from pydantic import SecretStr

    from downloader_bot.__main__ import compose
    from downloader_bot.config.settings import BotSettings
    from downloader_bot.infra.backend import Backend
    from src.config.settings import load_settings

    class Telegram(BaseSession):
        def __init__(self):
            super().__init__()
            self.sent = []

        async def close(self):
            pass

        async def make_request(self, bot, method, timeout=None):
            if isinstance(method, AnswerCallbackQuery):
                return True
            assert isinstance(method, (SendMessage, EditMessageText))
            message = Message.model_validate(
                {
                    "message_id": method.message_id
                    if isinstance(method, EditMessageText)
                    else 100 + len(self.sent),
                    "date": 0,
                    "chat": {"id": method.chat_id, "type": "private"},
                    "from": {
                        "id": 42,
                        "is_bot": True,
                        "first_name": "Papilio",
                    },
                    "text": method.text,
                    "reply_markup": method.reply_markup,
                }
            ).as_(bot)
            self.sent.append(message)
            return message

        async def stream_content(self, *args, **kwargs):
            yield b""

    session = Telegram()
    bot = Bot("42:test", session=session)
    config = BotSettings(
        token=SecretStr("42:test"),
        service_key=load_settings().downloader.service_key,
        backend_url="http://test",
    )
    dispatcher, _ = compose(bot, Backend(client, config), config, 42)

    async def incoming(id, text):
        await dispatcher.feed_update(
            bot,
            Update.model_validate(
                {
                    "update_id": id,
                    "message": {
                        "message_id": id,
                        "date": 0,
                        "chat": {"id": 123, "type": "private"},
                        "from": {
                            "id": 123,
                            "is_bot": False,
                            "first_name": "Owner",
                        },
                        "text": text,
                    },
                }
            ),
        )

    async def click(id, message, data):
        await dispatcher.feed_update(
            bot,
            Update.model_validate(
                {
                    "update_id": id,
                    "callback_query": {
                        "id": str(id),
                        "from": {
                            "id": 123,
                            "is_bot": False,
                            "first_name": "Owner",
                        },
                        "chat_instance": "test",
                        "data": data,
                        "message": message.model_dump(mode="json"),
                    },
                }
            ),
        )

    try:
        await incoming(1, "/search")
        await click(2, session.sent[-1], "ps:source:youtube")
        await incoming(3, "Daft Punk")
        results = session.sent[-1]
        action = results.reply_markup.inline_keyboard[0][0].callback_data
        await click(4, results, action)
        quality = session.sent[-1]
        buttons = [
            button.callback_data
            for row in quality.reply_markup.inline_keyboard
            for button in row
        ]
        assert any(value.endswith(":v720") for value in buttons)
        assert any(value.endswith(":a192") for value in buttons)
        # Direct links continue to use the existing quality flow.
        await incoming(5, "https://soundcloud.com/artist/song")
        buttons = [
            button.callback_data
            for row in session.sent[-1].reply_markup.inline_keyboard
            for button in row
        ]
        assert any(value.endswith(":a192") for value in buttons)
        assert all(":v720" not in value for value in buttons)
    finally:
        await dispatcher.storage.close()
        await bot.session.close()


async def test_restricted_soundcloud_hit_survives_snapshot_but_cannot_admit(
    client, monkeypatch
):
    async def catalogue(self, request):
        return SourceSearchPage(
            results=[
                SearchResult(
                    id="1",
                    title="Restricted song",
                    webpage_url="https://soundcloud.com/artist/song",
                    download_restricted=True,
                )
            ]
        )

    monkeypatch.setattr(SearchEngineClient, "page", catalogue)
    found = await client.post(
        "/internal/search/123",
        json={"platform": "soundcloud", "query": "restricted music"},
    )
    assert found.status_code == 200
    page = found.json()
    assert page["results"][0]["download_restricted"] is True
    selected = await client.get(
        f"/internal/search/123/{page['id']}/selection/0"
    )
    assert selected.status_code == 400
    assert selected.json()["error"]["message"] == "search_media_restricted"
