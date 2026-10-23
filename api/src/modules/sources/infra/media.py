"""Offline media conversion, called only inside a bounded source child."""

import json
import selectors
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from downloader_contracts.quality import DownloadProfile
from src.modules.sources.domain.media import input_container, output_plan

MEDIA_EXTENSIONS = {
    ".mp3",
    ".mp4",
    ".m4a",
    ".aac",
    ".wav",
    ".flac",
    ".ogg",
    ".opus",
    ".webm",
    ".mkv",
    ".mov",
    ".avi",
    ".m4v",
    ".flv",
    ".wmv",
    ".wma",
    ".asf",
    ".mpg",
    ".mpeg",
    ".aiff",
    ".aif",
    ".caf",
    ".amr",
}


def probe_media(path: Path, container: str) -> dict:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-f",
            container,
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        timeout=15,
    )
    return json.loads(result.stdout)


def normalize_media(
    path: Path,
    limit: int,
    *,
    required: bool,
    audio_only: bool = False,
    progress: Callable[[float], None] | None = None,
    metadata: dict[str, str] | None = None,
    profile: DownloadProfile = DownloadProfile.AUTO,
) -> Path:
    with path.open("rb") as source:
        container = input_container(source.read(4096))
    if container is None:
        if profile.audio_only:
            raise ValueError("unsupported_source")
        if required:
            raise ValueError("incomplete_file")
        return path
    media = probe_media(path, container)
    streams = media.get("streams", [])
    video = next(
        (
            s
            for s in streams
            if s.get("codec_type") == "video"
            and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if profile.value.startswith("v") and video is None:
        raise ValueError("unsupported_source")
    if audio_only or profile.audio_only:
        if audio is None:
            raise ValueError("unsupported_source")
        video = None
    plan = output_plan(
        video.get("codec_name") if video else None,
        audio.get("codec_name") if audio else None,
    )
    scaled = (
        video is not None
        and profile.value.startswith("v")
        and int(video.get("height") or 0) > profile.max_height
    )
    if scaled:
        plan = replace(plan, video_codec="libx264")
    if profile.audio_only:
        plan = replace(plan, audio_codec="libmp3lame")
    output = path.with_name(path.stem + "-ready" + plan.extension)
    duration = float(media.get("format", {}).get("duration") or 0)
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-threads",
        "1",
        "-protocol_whitelist",
        "file",
        "-f",
        container,
        "-i",
        str(path),
        "-map_metadata",
        "-1",
    ]
    if video:
        assert plan.video_codec is not None
        args += ["-map", f"0:{video['index']}", "-c:v", plan.video_codec]
        if plan.video_codec != "copy":
            args += [
                "-preset",
                "veryfast",
                "-crf",
                "27",
                "-threads",
                "1",
                "-pix_fmt",
                "yuv420p",
            ]
        if scaled:
            args += ["-vf", f"scale=-2:{profile.max_height}"]
        args += ["-movflags", "+faststart"]
    else:
        args += ["-vn"]
        tags = {
            str(key).casefold(): value
            for key, value in media.get("format", {}).get("tags", {}).items()
            if isinstance(value, str)
        }
        tags.update(metadata or {})
        for key in ("artist", "title", "album"):
            if value := tags.get(key):
                args += [
                    "-metadata",
                    key + "=" + value.replace("\x00", "")[:500],
                ]
    if audio:
        args += ["-map", f"0:{audio['index']}", "-c:a", plan.audio_codec]
        if plan.audio_codec != "copy":
            args += ["-b:a", f"{profile.audio_kbps}k" if not video else "128k"]
            if plan.audio_codec == "libmp3lame":
                # Speed up long AAC/Opus-to-MP3 conversions without changing
                # the established 192 kbps output bitrate.
                args += ["-compression_level", "7"]
    args += [str(output)]
    try:
        if progress is None:
            subprocess.run(args, check=True, capture_output=True, timeout=120)
        else:
            args[-1:-1] = ["-progress", "pipe:1", "-nostats"]
            _run_with_progress(args, duration, progress)
    except subprocess.TimeoutExpired:
        raise ValueError("transfer_failed") from None
    except subprocess.CalledProcessError as error:
        if error.returncode == -signal.SIGXFSZ or (
            output.exists() and output.stat().st_size >= limit
        ):
            raise ValueError("too_large") from None
        raise ValueError("incomplete_file") from None
    if not 0 < output.stat().st_size <= limit:
        raise ValueError("too_large")
    converted = probe_media(output, "mov" if video else "mp3")
    actual = float(converted.get("format", {}).get("duration") or 0)
    if not actual or (duration and actual < duration - 2):
        raise ValueError("incomplete_file")
    actual_streams = converted.get("streams", [])
    if video and not any(
        s.get("codec_name") == "h264" for s in actual_streams
    ):
        raise ValueError("incomplete_file")
    if audio and not any(
        s.get("codec_name") == ("aac" if video else "mp3")
        for s in actual_streams
    ):
        raise ValueError("incomplete_file")
    path.unlink()
    destination = path.with_suffix(plan.extension)
    output.rename(destination)
    return destination


def _run_with_progress(
    args: list[str], duration: float, progress: Callable[[float], None]
) -> None:
    process = subprocess.Popen(
        args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    )
    assert process.stdout is not None
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    deadline = time.monotonic() + 120
    latest_time = 0
    try:
        while process.poll() is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                process.kill()
                process.wait()
                raise subprocess.TimeoutExpired(args, 120)
            for _key, _ in selector.select(min(1, remaining)):
                line = process.stdout.readline()
                if not line:
                    continue
                name, separator, value = (
                    line.decode("ascii", "ignore").strip().partition("=")
                )
                if separator and name == "out_time_us" and value.isdecimal():
                    latest_time = max(latest_time, int(value or 0))
                    if duration > 0:
                        progress(
                            min(0.99, latest_time / (duration * 1_000_000))
                        )
        if process.wait() != 0:
            raise subprocess.CalledProcessError(process.returncode, args)
        progress(1.0)
    finally:
        selector.close()
        process.stdout.close()
