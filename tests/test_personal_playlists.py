import asyncio
import hashlib
import threading
from html.parser import HTMLParser
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery
from pydantic import SecretStr

from downloader_bot.config.settings import BotSettings
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.backend import Backend
from downloader_bot.infra.branding import DESCRIPTION, SHORT_DESCRIPTION
from downloader_bot.presentation_playlists import (
    playlist_entry_screen,
    playlist_screen,
    playlists_screen,
)
from downloader_bot.routers.downloads import Updates
from downloader_contracts.api import TransferProgress
from downloader_contracts.playlists import PlaylistView
from src.config.settings import Runtime
from src.modules.downloads.app.playlist_transfer import PlaylistTransfer
from src.modules.downloads.domain.records import PlaylistInput
from src.modules.sources.domain.artifacts import SourceFile, SourceMember
from src.modules.storage.app.playlists import PlaylistArtifacts
from src.modules.storage.infra.playlists import LocalPlaylistFiles


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.value = ""

    def handle_data(self, data):
        self.value += data


async def test_native_error_envelope_preserves_playlist_conflict():
    def conflict(request):
        return httpx.Response(
            409,
            json={
                "success": False,
                "error": {
                    "message": "playlist_changed",
                    "message_code": "server_error",
                },
            },
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(conflict)
    ) as client:
        backend = Backend(
            client,
            BotSettings(
                token=SecretStr("test"), service_key=SecretStr("x" * 32)
            ),
        )
        with pytest.raises(DownloadRequestFailed, match="playlist_changed"):
            await backend.playlist_get(123, str(uuid4()))


async def test_home_navigation_exits_unsubmitted_playlist_prompt(monkeypatch):
    state = FSMContext(
        MemoryStorage(), StorageKey(bot_id=123, chat_id=456, user_id=456)
    )
    await state.set_state("PlaylistInputState.title")
    await state.set_data({"prompt_id": 99})
    callback = CallbackQuery.model_validate(
        {
            "id": "callback",
            "from": {"id": 456, "is_bot": False, "first_name": "User"},
            "chat_instance": "private",
            "data": "menu:home",
            "message": {
                "message_id": 1,
                "date": 1,
                "chat": {"id": 456, "type": "private"},
                "text": "Home",
            },
        }
    )
    monkeypatch.setattr(CallbackQuery, "answer", AsyncMock())
    render = AsyncMock()
    monkeypatch.setattr(
        "downloader_bot.routers.downloads.answer_screen", render
    )
    await Updates(AsyncMock(), AsyncMock()).menu(callback, state)
    assert await state.get_state() is None and await state.get_data() == {}
    assert render.await_count == 1


def test_playlist_navigation_escapes_titles_and_fits_native_limits():
    values = [
        PlaylistView(
            id=uuid4(),
            title='<b>& "نام" 🦋' * 4,
            revision=2_000_000_000,
            urls=["https://www.youtube.com/watch?v=x&foo=%22"] * 50,
        )
        for _ in range(20)
    ]
    screens = [
        playlists_screen(values),
        playlist_screen(values[0]),
        playlist_screen(values[0], 40),
        playlist_entry_screen(values[0], 49),
    ]
    for screen in screens:
        visible = Text()
        visible.feed(screen.text)
        assert len(visible.value.encode("utf-16-le")) // 2 <= 1024
        assert all(
            len(button.action.encode()) <= 64
            for row in screen.buttons
            for button in row
        )
        assert "&lt;b&gt;" in screen.text or screen is screens[0]
    assert len(DESCRIPTION.encode("utf-16-le")) // 2 <= 512
    assert len(SHORT_DESCRIPTION.encode("utf-16-le")) // 2 <= 120


@pytest.mark.parametrize("tamper", ["digest", "symlink"])
def test_playlist_staging_rejects_tampered_files(tmp_path, tamper):
    id, token = str(uuid4()), str(uuid4())
    path = tmp_path / f"{id}-{token}.dat"
    path.write_bytes(b"file")
    path.with_suffix(".sha256").write_text(hashlib.sha256(b"file").hexdigest())
    if tamper == "digest":
        path.write_bytes(b"fail")
    else:
        target = tmp_path / "other"
        path.rename(target)
        path.symlink_to(target)
    with pytest.raises(ValueError, match="incomplete_file"):
        LocalPlaylistFiles(
            Runtime(service_key="x" * 32, artifact_root=tmp_path)
        ).stage(id, token, 0, "song.mp3", 4)


async def test_playlist_disk_stage_does_not_block_loop_and_waits_on_cancel():
    released, finished = threading.Event(), threading.Event()

    class Disk:
        def stage(self, *args):
            assert released.wait(timeout=1)
            finished.set()

    loop = asyncio.get_running_loop()
    task = asyncio.create_task(
        PlaylistArtifacts(Disk()).stage(
            str(uuid4()), str(uuid4()), 0, "song.mp3", 4
        )
    )
    loop.call_later(0.02, task.cancel)
    loop.call_later(0.04, released.set)
    with pytest.raises(asyncio.CancelledError):
        await task
    assert finished.is_set()


async def test_playlist_progress_uses_whole_snapshot_and_stages_in_order(
    tmp_path,
):
    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)
    id, token = str(uuid4()), str(uuid4())

    class Source:
        calls = []

        async def download(self, id, token, url, progress):
            self.calls.append(url)
            await progress(TransferProgress(bytes=2, percent=50))
            data = b"media"
            path = tmp_path / f"{id}-{token}.dat"
            path.write_bytes(data)
            path.with_suffix(".sha256").write_text(
                hashlib.sha256(data).hexdigest()
            )
            return SourceFile(5, "track.mp3")

    source = Source()
    reports = []

    async def progress(snapshot):
        reports.append(snapshot)
        return True

    snapshot = PlaylistInput(
        str(uuid4()),
        "Mix",
        1,
        ("https://example.com/1.mp3", "https://example.com/2.mp3"),
    )
    file, members = await PlaylistTransfer(
        source, PlaylistArtifacts(LocalPlaylistFiles(config)), config
    ).download(id, token, snapshot, progress)
    assert source.calls == list(snapshot.urls)
    assert [p.percent for p in reports] == [25, 50, 75, 100]
    assert [p.completed_items for p in reports] == [0, 1, 1, 2]
    assert all(p.basis == "items" and p.total_items == 2 for p in reports)
    assert file.bytes == 10 and [m.index for m in members] == [0, 1]
    assert not list(tmp_path.glob("*.dat"))
    assert [p.read_bytes() for p in sorted(tmp_path.rglob("*.dat"))] == [
        b"media",
        b"media",
    ]


async def test_playlist_rejects_nested_collections_without_sending(tmp_path):
    class Source:
        async def download(self, *args):
            return SourceFile(
                5,
                "album.zip",
                members=(
                    SourceMember("a", "a.mp3", 2),
                    SourceMember("b", "b.mp3", 3),
                ),
            )

    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)

    async def progress(snapshot):
        return True

    playlist = PlaylistInput(
        str(uuid4()),
        "Mix",
        1,
        ("https://example.com/album", "https://example.com/song"),
    )
    with pytest.raises(ValueError, match="nested_playlist_unsupported"):
        await PlaylistTransfer(
            Source(), PlaylistArtifacts(LocalPlaylistFiles(config)), config
        ).download(str(uuid4()), str(uuid4()), playlist, progress)


@pytest.mark.parametrize("filename", ["archive.zip", "photo.jpg"])
async def test_personal_playlist_rejects_non_media_files(tmp_path, filename):
    class Source:
        async def download(self, *args):
            return SourceFile(4, filename)

    config = Runtime(service_key="x" * 32, artifact_root=tmp_path)

    async def progress(snapshot):
        return True

    playlist = PlaylistInput(
        str(uuid4()), "Music", 1, ("https://example.com/file",)
    )
    with pytest.raises(ValueError, match="playlist_media_required"):
        await PlaylistTransfer(
            Source(), PlaylistArtifacts(LocalPlaylistFiles(config)), config
        ).download(str(uuid4()), str(uuid4()), playlist, progress)


async def test_personal_playlist_enforces_combined_budget(tmp_path):
    config = Runtime(
        service_key="x" * 32, artifact_root=tmp_path, max_bytes=1024
    )

    class Source:
        calls = 0

        async def download(self, id, token, url, progress):
            self.calls += 1
            await progress(TransferProgress(bytes=700, percent=100))
            path = tmp_path / f"{id}-{token}.dat"
            path.write_bytes(b"x" * 700)
            path.with_suffix(".sha256").write_text(
                hashlib.sha256(path.read_bytes()).hexdigest()
            )
            return SourceFile(700, "song.mp3")

    source = Source()

    async def progress(snapshot):
        return True

    playlist = PlaylistInput(
        str(uuid4()),
        "Music",
        1,
        tuple(f"https://example.com/{i}.mp3" for i in range(3)),
    )
    with pytest.raises(ValueError, match="too_large"):
        await PlaylistTransfer(
            source, PlaylistArtifacts(LocalPlaylistFiles(config)), config
        ).download(str(uuid4()), str(uuid4()), playlist, progress)
    assert source.calls == 2
