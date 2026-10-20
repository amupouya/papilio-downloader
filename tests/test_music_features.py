import asyncio
import hashlib
from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from downloader_bot.app.music_cards import MusicCards
from downloader_bot.presentation_music import (
    lyric_pages,
    lyrics_screen,
    music_results,
    recognition_screen,
)
from downloader_bot.presentation_playlists import playlist_screen
from downloader_contracts.music import (
    LyricsQuery,
    LyricsView,
    MusicResults,
    MusicTrack,
    RecognitionNotice,
    RecognitionView,
)
from downloader_contracts.playlists import PlaylistMemberView, PlaylistView
from src.config.settings import Runtime
from src.modules.lyrics.app.lyrics import LyricsLookup
from src.modules.music_search.app.search import MusicSearch
from src.modules.storage.infra.recognition_inputs import RecognitionInputs


def song(**changes):
    return MusicTrack(
        title="Song",
        artist="Artist",
        provider="test",
        provider_id="1",
        **changes,
    )


async def test_music_search_keeps_partial_provider_results():
    apple = SimpleNamespace(search=AsyncMock(return_value=[song()]))
    missing = SimpleNamespace(search=AsyncMock(side_effect=TimeoutError))
    result = await MusicSearch(apple, missing).search("Artist Song")
    assert len(result.tracks) == 1 and result.unavailable == ["musicbrainz"]


async def test_wrong_version_lyrics_are_never_returned_as_exact():
    catalogue = SimpleNamespace(
        get=AsyncMock(
            return_value=LyricsView(
                title="Song (Live)",
                artist="Artist",
                text="Wrong version",
                status="found",
            )
        )
    )
    result = await LyricsLookup(catalogue).get(
        LyricsQuery(title="Song", artist="Artist")
    )
    assert result.status == "not_found" and result.text is None


async def test_late_queued_card_cannot_overwrite_recognized_track():
    shown = []

    async def edit(owner, message_id, screen):
        shown.append(screen.text)
        await asyncio.sleep(0)
        return True

    cards = MusicCards(SimpleNamespace(edit=edit))
    id = uuid4()
    matched = RecognitionNotice(
        owner_id=123,
        message_id=4,
        result=RecognitionView(id=id, status="matched", track=song()),
    )
    queued = matched.model_copy(
        update={"result": RecognitionView(id=id, status="queued")}
    )
    await cards.show(matched)
    await cards.show(queued)
    assert len(shown) == 1 and "Artist" in shown[0]


async def test_uploaded_samples_are_bounded_hashed_and_owned(tmp_path):
    files = RecognitionInputs(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    id = str(uuid4())

    async def chunks():
        yield b"sample"

    await files.write(123, id, chunks())
    path = await files.get(123, id)
    assert path.read_bytes() == b"sample"
    assert (
        path.with_suffix(".sha256").read_text()
        == hashlib.sha256(b"sample").hexdigest()
    )
    with pytest.raises(ValueError, match="incomplete_file"):
        await files.get(456, id)
    await files.remove(123, id)
    assert not path.exists()


async def test_oversized_sample_is_not_left_on_disk(tmp_path):
    files = RecognitionInputs(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    id = str(uuid4())

    async def chunks():
        yield b"x" * 16_000_001

    with pytest.raises(ValueError, match="too_large"):
        await files.write(123, id, chunks())
    assert not list(tmp_path.rglob("*.dat"))


async def test_cleanup_preserves_queued_inputs_and_removes_terminal_files(
    tmp_path,
):
    import os
    import time

    files = RecognitionInputs(
        Runtime(service_key="x" * 32, artifact_root=tmp_path)
    )
    id = str(uuid4())

    async def chunks():
        yield b"sample"

    await files.write(123, id, chunks())
    path = await files.get(123, id)
    for file in (path, path.with_suffix(".sha256")):
        os.utime(file, (time.time() - 600, time.time() - 600))
    await files.sweep(((123, id),))
    assert path.exists()
    await files.sweep(())
    assert not path.exists() and not path.with_suffix(".sha256").exists()


def test_playlist_shows_real_titles_and_individual_replay_actions():
    item_id = uuid4()
    value = PlaylistView(
        id=uuid4(),
        title="Mix",
        revision=1,
        urls=["https://example.com/song"],
        members=[
            PlaylistMemberView(
                url="https://example.com/song",
                item_id=item_id,
                filename="song.mp3",
                title="Artist & Song",
            )
        ],
    )
    screen = playlist_screen(value)
    assert "Artist &amp; Song" in screen.text
    assert any(
        button.action == f"lib:get:{item_id}"
        for row in screen.buttons
        for button in row
    )


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.value = ""

    def handle_data(self, value):
        self.value += value


def test_music_screens_escape_input_and_respect_telegram_limits():
    track = MusicTrack(
        title="<&" * 150, artist="🎧" * 150, provider="test", provider_id="1"
    )
    lyrics = LyricsView(
        title=track.title,
        artist=track.artist,
        text="🎵" * 10000,
        status="found",
    )
    screens = [
        recognition_screen(
            RecognitionView(id=uuid4(), status="matched", track=track)
        ),
        music_results(MusicResults(tracks=[track] * 10), "12345678"),
        lyrics_screen(lyrics, "12345678"),
    ]
    for screen in screens:
        text = Text()
        text.feed(screen.text)
        assert len(text.value.encode("utf-16-le")) // 2 <= 4096
        assert all(
            len(button.action.encode()) <= 64
            for row in screen.buttons
            for button in row
        )


def test_lyric_pagination_keeps_every_line_in_order():
    text = ("A complete line of lyrics\n" * 80) + ("🎵" * 4000)
    pages = lyric_pages(text)
    assert "".join(pages) == text
    assert all(len(page) <= 1800 for page in pages)
    assert pages[0].endswith("\n")


def test_unverified_host_does_not_offer_audio_recognition():
    from downloader_bot.config.settings import BotSettings
    from downloader_bot.presentation_music import music_home

    settings = BotSettings(token="test", service_key="s" * 32)
    assert settings.recognition_enabled is False
    screen = music_home(settings.recognition_enabled)
    actions = [button.action for row in screen.buttons for button in row]
    assert "mu:find" not in actions
    assert "mu:search" in actions


async def test_disabled_recognition_does_not_upload_or_admit_a_file():
    from downloader_bot.routers.music import MusicUpdates

    remote = SimpleNamespace(recognize_file=AsyncMock())
    samples = SimpleNamespace(file=AsyncMock())
    message = SimpleNamespace(answer=AsyncMock())
    updates = MusicUpdates(remote, None, None, 1, None, samples, False)
    await updates.upload(message, None)
    samples.file.assert_not_called()
    remote.recognize_file.assert_not_called()
    assert " /music " in message.answer.call_args.args[0]


def test_music_discovery_does_not_resolve_unavailable_recordings_first(
    monkeypatch, tmp_path
):
    import io
    import json

    import yt_dlp

    from src.modules.sources.infra import extract_child

    class CatalogueOnly:
        def __init__(self, params):
            self.params = params

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def extract_info(self, query, download):
            if self.params.get("extract_flat") != "in_playlist":
                raise ValueError("First recording has no available formats")
            return {
                "entries": [
                    {
                        "title": "Available song",
                        "uploader": "Artist",
                        "duration": 180,
                        "webpage_url": "https://soundcloud.com/artist/song",
                    }
                ]
            }

    monkeypatch.setattr(yt_dlp, "YoutubeDL", CatalogueOnly)
    monkeypatch.setattr(
        extract_child.resource, "setrlimit", lambda *args: None
    )
    monkeypatch.setattr(extract_child, "install_public_network", lambda: None)
    monkeypatch.setattr(
        extract_child.sys,
        "stdin",
        io.StringIO(
            json.dumps(
                {
                    "url": "https://soundcloud.com/",
                    "root": str(tmp_path),
                    "max_bytes": 2000000,
                    "music_query": "Artist Song",
                }
            )
        ),
    )
    result = extract_child.main()
    assert len(result["tracks"]) == 1
    assert result["tracks"][0]["title"] == "Available song"


def test_preview_cannot_be_selected_in_place_of_a_full_recording():
    from src.modules.sources.infra.failures import failure_code
    from src.modules.sources.infra.formats import BudgetFormats

    preview = {
        "format_id": "http_mp3_preview",
        "has_drm": False,
        "acodec": "mp3",
        "vcodec": "none",
        "filesize": 100000,
    }
    full = {**preview, "format_id": "http_mp3_full", "filesize": 3000000}
    select = BudgetFormats(5000000, 180, audio_only=True)
    assert list(select({"formats": [full, preview]})) == [full]
    with pytest.raises(ValueError):
        list(select({"formats": [preview]}))
    assert (
        failure_code(ValueError("music_source_unavailable"))
        == "music_source_unavailable"
    )
