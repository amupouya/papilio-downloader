from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from downloader_bot.domain.screens import Screen
from downloader_bot.infra.screens import navigate_screen


@pytest.mark.parametrize("kind", ["audio", "video", "document", "animation"])
async def test_delivered_file_opens_navigation_without_editing_the_file(kind):
    message = SimpleNamespace(
        audio=None,
        video=None,
        document=None,
        animation=None,
        answer=AsyncMock(),
        edit_text=AsyncMock(),
    )
    setattr(message, kind, object())
    await navigate_screen(message, Screen("Your playlists"))
    message.answer.assert_awaited_once()
    message.edit_text.assert_not_awaited()


async def test_text_navigation_updates_the_existing_screen():
    message = SimpleNamespace(
        audio=None,
        video=None,
        document=None,
        animation=None,
        photo=None,
        answer=AsyncMock(),
        edit_text=AsyncMock(),
    )
    await navigate_screen(message, Screen("Your playlists"))
    message.edit_text.assert_awaited_once()
    message.answer.assert_not_awaited()
