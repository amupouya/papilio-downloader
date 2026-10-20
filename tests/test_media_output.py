import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from downloader_bot.infra.telegram import TelegramClient
from src.modules.sources.domain.media import input_container
from src.modules.sources.infra.media import normalize_media

pytestmark = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="FFmpeg tools required",
)


def probe(path: Path) -> dict:
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ]
        )
    )


def test_audio_is_encoded_as_mp3_and_keeps_complete_duration(tmp_path):
    source = tmp_path / "song.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440",
            "-t",
            "3",
            str(source),
        ],
        check=True,
    )
    result = normalize_media(
        source,
        1_000_000,
        required=True,
        metadata={"artist": "Singer", "title": "Song"},
    )
    media = probe(result)
    assert result.suffix == ".mp3" and not source.exists()
    assert media["streams"][0]["codec_name"] == "mp3"
    assert abs(float(media["format"]["duration"]) - 3) < 0.2
    assert media["format"]["tags"]["artist"] == "Singer"
    assert media["format"]["tags"]["title"] == "Song"


def test_webm_video_becomes_playable_mp4_without_shortening(tmp_path):
    source = tmp_path / "video.webm"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=160x120:rate=12",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440",
            "-t",
            "3",
            "-c:v",
            "libvpx-vp9",
            "-c:a",
            "libopus",
            str(source),
        ],
        check=True,
    )
    result = normalize_media(source, 1_000_000, required=True)
    media = probe(result)
    assert result.suffix == ".mp4" and not source.exists()
    assert {s["codec_name"] for s in media["streams"]} == {"h264", "aac"}
    assert abs(float(media["format"]["duration"]) - 3) < 0.2


def test_conversion_rejects_oversize_without_returning_a_truncated_track(
    tmp_path,
):
    source = tmp_path / "song.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440",
            "-t",
            "3",
            str(source),
        ],
        check=True,
    )
    with pytest.raises(ValueError, match="too_large"):
        normalize_media(source, 1024, required=True)
    assert source.exists()


def test_remote_manifest_is_not_opened_as_local_media(tmp_path):
    source = tmp_path / "manifest.mp4"
    source.write_text("#EXTM3U\nfile:///etc/passwd\n")
    assert input_container(source.read_bytes()) is None
    with pytest.raises(ValueError, match="incomplete_file"):
        normalize_media(source, 1_000_000, required=True)


@pytest.mark.parametrize(
    ("filename", "method"),
    [
        ("song.mp3", "send_audio"),
        ("movie.mp4", "send_video"),
        ("collection.zip", "send_document"),
    ],
)
async def test_telegram_uses_the_correct_native_media_method(filename, method):
    calls = []

    class Telegram:
        def __getattr__(self, name):
            async def send(owner, file, **kwargs):
                assert name == method and owner == 123
                calls.append(name)
                return SimpleNamespace(message_id=88)

            return send

    result = await TelegramClient(Telegram()).send_file(
        123, Path("test-only.dat"), filename, "Complete file"
    )
    assert result.outcome == "sent" and result.message_id == 88
    assert calls == [method]


def test_progress_accepts_ffmpeg_unknown_time_before_first_timestamp():
    import sys

    from src.modules.sources.infra.media import _run_with_progress

    progress = []
    _run_with_progress(
        [
            sys.executable,
            "-c",
            "import time; print('out_time_us=N/A',flush=True); "
            "time.sleep(0.1); print('out_time_us=500000',flush=True); "
            "time.sleep(0.1)",
        ],
        1,
        progress.append,
    )
    assert progress[-1] == 1.0
    assert 0.5 in progress
