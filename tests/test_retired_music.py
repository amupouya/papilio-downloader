from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from downloader_bot.infra.branding import COMMANDS
from downloader_bot.infra.telegram import TelegramClient
from downloader_bot.presentation import home_screen
from downloader_bot.routers.retired_music import RetiredMusicUpdates
from downloader_contracts.media import MediaMetadata


def test_home_and_command_menu_no_longer_offer_discovery():
    assert not {"music", "lyrics", "recognize"} & {c.command for c in COMMANDS}
    actions = [b.action for row in home_screen().buttons for b in row]
    assert all(not action.startswith("mu:") for action in actions)
    assert "menu:new" in actions and "menu:playlists" in actions


async def test_old_discovery_buttons_are_explicitly_retired():
    callback = SimpleNamespace(answer=AsyncMock())
    await RetiredMusicUpdates().removed(callback)
    callback.answer.assert_awaited_once_with(
        "این بخش از بات حذف شده است.", show_alert=True
    )


async def test_old_music_command_returns_the_download_home():
    message = SimpleNamespace(answer_photo=AsyncMock())
    await RetiredMusicUpdates().home(message)
    sent = message.answer_photo.call_args.kwargs
    actions = [
        b.callback_data
        for row in sent["reply_markup"].inline_keyboard
        for b in row
    ]
    assert "menu:new" in actions
    assert not any(action.startswith("mu:") for action in actions)


async def test_audio_keeps_artist_and_playlist_without_search():
    bot = SimpleNamespace(
        send_audio=AsyncMock(return_value=SimpleNamespace(message_id=8))
    )
    client = TelegramClient(bot)
    await client.send_file(
        123,
        Path("song.dat"),
        "song.mp3",
        "",
        media=MediaMetadata(
            provider="soundcloud", title="Song", author="Artist"
        ),
        details_action="md:00000000-0000-4000-8000-000000000001:-1:0",
    )
    sent = bot.send_audio.call_args.kwargs
    assert sent["performer"] == "Artist" and sent["title"] == "Song"
    actions = [
        b.callback_data
        for row in sent["reply_markup"].inline_keyboard
        for b in row
    ]
    assert any(action.startswith("lib:add:") for action in actions)
    assert all(not action.startswith("mu:") for action in actions)
