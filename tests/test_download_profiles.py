import json
import subprocess

import pytest

from downloader_contracts.api import Admission
from downloader_contracts.quality import DownloadProfile
from src.modules.sources.domain.formats import MediaFormat, choose_formats
from src.modules.sources.infra.media import normalize_media


def test_profiles_are_bounded_and_video_ceiling_changes_source_choice():
    with pytest.raises(ValueError):
        Admission(
            owner_id=1,
            request_key="x",
            url="https://example.com/a",
            profile="a999",
        )
    formats = tuple(
        MediaFormat(str(h), 100, h, True, True, h, True, True)
        for h in (360, 480, 720, 1080)
    )
    for height in (360, 480, 720, 1080):
        assert choose_formats(formats, 1000, height) == (str(height),)


@pytest.mark.parametrize(
    "profile",
    [
        DownloadProfile.AUDIO_128,
        DownloadProfile.AUDIO_192,
        DownloadProfile.AUDIO_320,
        DownloadProfile.VIDEO_360,
    ],
)
def test_video_output_profile_has_real_stream_and_bitrate(tmp_path, profile):
    source = tmp_path / "source.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=640x480:rate=12",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440",
            "-t",
            "3",
            "-c:v",
            "libx264",
            "-threads",
            "1",
            "-c:a",
            "aac",
            str(source),
        ],
        check=True,
    )
    output = normalize_media(source, 2_000_000, required=True, profile=profile)
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(output),
            ]
        )
    )
    assert abs(float(data["format"]["duration"]) - 3) < 0.2
    if profile.audio_only:
        assert output.suffix == ".mp3"
        assert (
            len(data["streams"]) == 1
            and data["streams"][0]["codec_name"] == "mp3"
        )
        assert (
            abs(
                int(data["streams"][0]["bit_rate"]) - profile.audio_kbps * 1000
            )
            < 1000
        )
    else:
        assert output.suffix == ".mp4"
        stream = next(s for s in data["streams"] if s["codec_type"] == "video")
        assert stream["codec_name"] == "h264" and stream["height"] == 360


def test_share_identity_preserves_content_options():
    from src.modules.sources.domain.identities import canonical_download_url

    expected = "https://www.youtube.com/watch?v=BaW_jenozKc"
    assert (
        canonical_download_url("https://youtu.be/BaW_jenozKc?si=share")
        == expected
    )
    assert canonical_download_url(expected + "&utm_source=share") == expected
    for url in [
        expected + "&t=60",
        expected + "&list=playlist",
        "https://youtube.com.evil/watch?v=BaW_jenozKc",
    ]:
        assert canonical_download_url(url) == url


def test_explicit_hd_prioritizes_resolution_over_avoiding_conversion():
    formats = (
        MediaFormat("compatible", 100, 480, True, True, 1, True, True),
        MediaFormat("hd", 100, 720, True, True, 2, False, True),
    )
    assert choose_formats(formats, 1000, 720, prefer_quality=True) == ("hd",)
    assert choose_formats(formats, 1000) == ("compatible",)


async def test_audio_intent_rejects_an_engine_that_returns_video():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from src.config.settings import Runtime
    from src.modules.sources.app.transfers import SourceTransfers
    from src.modules.sources.domain.artifacts import SourceFile
    from src.modules.sources.domain.errors import TransferFailed

    engine = SimpleNamespace(
        download=AsyncMock(return_value=SourceFile(100, "bad.mp4"))
    )
    transfers = SourceTransfers(
        SimpleNamespace(),
        engine,
        SimpleNamespace(),
        Runtime(service_key="x" * 32),
    )
    with pytest.raises(TransferFailed, match="unsupported_source"):
        await transfers.download(
            "job",
            "attempt",
            "https://www.youtube.com/watch?v=BaW_jenozKc",
            AsyncMock(return_value=True),
            DownloadProfile.AUDIO_128,
        )
    assert (
        engine.download.await_args.kwargs["profile"]
        == DownloadProfile.AUDIO_128
    )
