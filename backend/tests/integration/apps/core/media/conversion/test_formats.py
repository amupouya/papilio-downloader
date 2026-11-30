from collections.abc import AsyncGenerator
from pathlib import Path
from shutil import which
from subprocess import DEVNULL

import pytest
from anyio import run_process
from papilio.core.config import StorageConfig

from src.apps.core.media.conversion.infra.ffmpeg.conversion import (
    FormatConversion,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.media.inspection.infra.ffprobe.files import FFprobeInspector
from src.shared.media.results import MediaBody

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        which("ffmpeg") is None or which("ffprobe") is None,
        reason="Requires the native media tools",
    ),
]


async def test_preserves_native_video_and_copies_audio_packets(
    tmp_path: Path,
) -> None:
    original = tmp_path / "source.mp4"
    await run_process(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=640x480:d=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=550:duration=1",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            str(original),
        ],
        stderr=DEVNULL,
    )
    data = original.read_bytes()

    async def chunks() -> AsyncGenerator[bytes]:
        yield data

    config = StorageConfig(
        path=str(tmp_path),
        temp_dir=str(tmp_path),
        max_file_size=5 * 1024 * 1024,
        allowed_extensions=[],
    )
    converter = FormatConversion(config, FFprobeInspector())
    conversion_limits: list[int] = []

    async def converting(timeout_seconds: int) -> None:
        conversion_limits.append(timeout_seconds)

    async with converter.open(
        "original.mp4",
        "video/mp4",
        MediaBody(len(data), chunks()),
        OutputFormat.VIDEO_720,
        on_conversion=converting,
    ) as native:
        assert b"".join([part async for part in native.body.chunks]) == data
    assert not conversion_limits

    output = tmp_path / "audio.m4a"
    async with converter.open(
        "original.mp4",
        "video/mp4",
        MediaBody(len(data), chunks()),
        OutputFormat.AUDIO,
        on_conversion=converting,
    ) as audio:
        assert len(conversion_limits) == 1 and conversion_limits[0] > 0
        assert audio.mime_type == "audio/mp4"
        output.write_bytes(
            b"".join([part async for part in audio.body.chunks])
        )
    hashes = []
    for file in (original, output):
        computed = await run_process(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(file),
                "-map",
                "0:a:0",
                "-c:a",
                "copy",
                "-f",
                "hash",
                "-",
            ]
        )
        hashes.append(computed.stdout)
    assert hashes[0] == hashes[1]
