import base64
from html import unescape
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from downloader_bot.infra.telegram import TelegramClient
from downloader_bot.presentation import delivery_caption
from downloader_bot.presentation_media import detail_pages
from downloader_contracts.api import DeliveryRequest
from downloader_contracts.media import MediaMetadata
from src.modules.sources.infra.metadata import public_metadata


def test_public_facts_preserve_zero_and_parent_caption_without_credentials():
    result = public_metadata(
        "instagram",
        {
            "title": "Clip",
            "like_count": 0,
            "comment_count": 12,
            "view_count": -1,
            "duration": float("nan"),
            "http_headers": {"Cookie": "private"},
            "thumbnail": "https://signed.invalid/?token=secret",
        },
        {"description": "Original caption", "uploader": "Creator"},
    )
    assert result["description"] == "Original caption"
    assert result["likes"] == 0 and result["comments"] == 12
    assert result["views"] is None and result["duration"] is None
    assert "secret" not in str(result) and "private" not in str(result)


def test_all_description_pages_survive_html_and_surrogate_limits():
    description = "<&🎵>" * 4000
    media = MediaMetadata(provider="youtube", description=description)
    pages = detail_pages(media)
    restored = "".join(unescape(page) for page in pages)
    assert description in restored
    assert all(len(unescape(p).encode("utf-16-le")) // 2 < 4000 for p in pages)
    request = DeliveryRequest(
        id=uuid4(),
        token=uuid4(),
        owner_id=123,
        filename="movie.mp4",
        bytes=100,
        media=media,
    )
    assert (
        len(unescape(delivery_caption(request)).encode("utf-16-le")) // 2
        < 1024
    )


def test_cover_rejects_invalid_and_oversized_payloads():
    for value in (
        "not base64",
        base64.b64encode(b"not jpeg").decode(),
        base64.b64encode(b"\xff\xd8\xff" + b"x" * 128000).decode(),
    ):
        with pytest.raises(ValidationError):
            MediaMetadata(provider="instagram", cover_jpeg=value)


async def test_video_cover_and_styled_details_button_share_one_send():
    calls = []

    class Telegram:
        async def send_video(self, owner, upload, **options):
            calls.append(options)
            assert options["cover"].data == b"\xff\xd8\xffimage"
            assert options["parse_mode"] == "HTML"
            button = options["reply_markup"].inline_keyboard[0][0]
            assert (
                button.style == "primary"
                and button.callback_data == "md:job:-1:0"
            )
            return SimpleNamespace(message_id=17)

    media = MediaMetadata(
        provider="instagram",
        cover_jpeg=base64.b64encode(b"\xff\xd8\xffimage").decode(),
    )
    result = await TelegramClient(Telegram()).send_file(
        123,
        Path("media.dat"),
        "clip.mp4",
        "Caption",
        media=media,
        details_action="md:job:-1:0",
    )
    assert result.outcome == "sent" and result.message_id == 17
    assert len(calls) == 1


async def test_uncertain_cover_send_is_not_retried_without_artwork():
    class Telegram:
        calls = 0

        async def send_video(self, *args, **kwargs):
            self.calls += 1
            raise TimeoutError()

    telegram = Telegram()
    result = await TelegramClient(telegram).send_file(
        123,
        Path("media.dat"),
        "clip.mp4",
        "Caption",
        media=MediaMetadata(provider="instagram"),
    )
    assert result.outcome == "unknown" and telegram.calls == 1


def test_cover_snapshot_converts_public_artwork_and_cleans_scratch(tmp_path):
    import io
    import subprocess

    from src.modules.sources.infra.covers import cover_snapshot

    source = tmp_path / "fixture.jpg"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=red:s=640x480",
            "-frames:v",
            "1",
            str(source),
        ],
        check=True,
    )
    original = source.read_bytes()

    class Downloader:
        params = {"socket_timeout": 20}
        calls = 0

        def urlopen(self, url):
            self.calls += 1
            assert self.params["socket_timeout"] == 5
            return io.BytesIO(original)

    client = Downloader()
    result = cover_snapshot(
        client, {"thumbnail": "https://example.com/art.jpg"}, tmp_path
    )
    assert result is not None
    assert base64.b64decode(result).endswith(b"\xff\xd9")
    assert client.params["socket_timeout"] == 20
    assert not (tmp_path / "cover-input").exists()
    assert not (tmp_path / "cover.jpg").exists()
    assert (
        cover_snapshot(
            client, {"thumbnail": "http://127.0.0.1/private"}, tmp_path
        )
        is None
    )
    assert client.calls == 1


async def test_metadata_refresh_shares_heavy_slot_without_blocking_loop():
    import asyncio
    from unittest.mock import AsyncMock

    from src.modules.sources.infra.catalogue import CatalogueProcess

    slots = asyncio.Semaphore(1)
    process = CatalogueProcess(slots)
    process._request = AsyncMock(
        return_value=MediaMetadata(
            provider="spotify", title="Track"
        ).model_dump()
    )
    async with slots:
        task = asyncio.create_task(
            process.describe(
                "https://open.spotify.com/track/3n3Ppam7vgaVa1iaRUc9Lp"
            )
        )
        await asyncio.sleep(0.02)
        assert not task.done()
        process._request.assert_not_called()
    assert (await task).title == "Track"
    process._request.side_effect = ValueError("spotify_unavailable")
    assert (
        await process.describe(
            "https://open.spotify.com/track/3n3Ppam7vgaVa1iaRUc9Lp"
        )
        is None
    )


def test_cover_availability_uses_compatible_facts_extension():
    media = MediaMetadata(
        provider="spotify", facts={"cover_status": "not_provided"}
    )
    assert "cover_status" not in media.model_dump()
    restored = MediaMetadata.model_validate_json(media.model_dump_json())
    assert restored.facts["cover_status"] == "not_provided"
