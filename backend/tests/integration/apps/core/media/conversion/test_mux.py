from collections.abc import AsyncIterator
from json import loads
from pathlib import Path
from shutil import which

import pytest
from anyio import run_process

from src.apps.core.media.conversion.infra.ffmpeg.mux import MP4TrackMuxer

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        which("ffmpeg") is None or which("ffprobe") is None,
        reason="native FFmpeg input and output verification requires FFmpeg",
    ),
]


async def test_native_mux_copies_audio_and_video(tmp_path: Path) -> None:
    movie = tmp_path / "movie.mp4"
    sound = tmp_path / "audio.mp4"
    output = tmp_path / "muxed.mp4"
    for source, codec, path in (
        ("color=size=96x64:rate=10", "libx264", movie),
        ("sine=frequency=440:sample_rate=44100", "aac", sound),
    ):
        await run_process(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                source,
                "-t",
                "1",
                "-c",
                codec,
                str(path),
            ]
        )

    async def chunks(path: Path) -> AsyncIterator[bytes]:
        data = path.read_bytes()
        yield data[:512]
        yield data[512:]

    async with MP4TrackMuxer().open(
        chunks(movie), chunks(sound), max_bytes=128 * 1024
    ) as received:
        output.write_bytes(b"".join([part async for part in received]))
    command = await run_process(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_name,codec_type",
            "-of",
            "json",
            str(output),
        ]
    )
    streams = loads(command.stdout)["streams"]
    assert [(s["codec_type"], s["codec_name"]) for s in streams] == [
        ("video", "h264"),
        ("audio", "aac"),
    ]
