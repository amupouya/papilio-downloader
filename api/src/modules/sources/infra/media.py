"""Offline media conversion, called only inside a bounded source child."""

import json
import signal
import subprocess
from pathlib import Path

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
    path: Path, limit: int, *, required: bool, audio_only: bool = False
) -> Path:
    with path.open("rb") as source:
        container = input_container(source.read(4096))
    if container is None:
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
    if audio_only:
        video = None
    plan = output_plan(
        video.get("codec_name") if video else None,
        audio.get("codec_name") if audio else None,
    )
    output = path.with_name(path.stem + "-ready" + plan.extension)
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
        args += ["-movflags", "+faststart"]
    else:
        args += ["-vn"]
    if audio:
        args += ["-map", f"0:{audio['index']}", "-c:a", plan.audio_codec]
        if plan.audio_codec != "copy":
            args += ["-b:a", "192k" if not video else "128k"]
    args += [str(output)]
    try:
        subprocess.run(args, check=True, capture_output=True, timeout=120)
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
    duration = float(media.get("format", {}).get("duration") or 0)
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
