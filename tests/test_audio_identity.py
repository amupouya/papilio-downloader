from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from downloader_bot.infra.telegram import TelegramClient
from downloader_contracts.media import MediaMetadata


@pytest.mark.parametrize(
    ("media", "artist", "title"),
    [
        (
            MediaMetadata(provider="spotify", title="Song", author="Singer"),
            "Singer",
            "Song",
        ),
        (
            MediaMetadata(
                provider="youtube",
                title="Official video",
                author="Uploader",
                facts={"artist": "Singer", "track": "Song"},
            ),
            "Singer",
            "Song",
        ),
        (
            MediaMetadata(
                provider="soundcloud", title="Track", author="Creator"
            ),
            "Creator",
            "Track",
        ),
        (
            MediaMetadata(provider="instagram", title="Reel", author="Poster"),
            None,
            "Reel",
        ),
        (None, None, None),
    ],
)
async def test_audio_player_gets_recording_identity_without_inventing_artist(
    media, artist, title
):
    telegram = SimpleNamespace(
        send_audio=AsyncMock(return_value=SimpleNamespace(message_id=9))
    )
    result = await TelegramClient(telegram).send_file(
        123, Path("song.dat"), "song.mp3", "", media=media
    )
    assert result.outcome == "sent"
    sent = telegram.send_audio.call_args.kwargs
    assert sent["performer"] == artist and sent["title"] == title
