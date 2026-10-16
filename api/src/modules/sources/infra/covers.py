"""Public media metadata and presentation support."""

import base64
import subprocess
from pathlib import Path

from yt_dlp.networking import Request

from src.modules.sources.domain.urls import validate_url


def cover_snapshot(downloader, entry: dict, root: Path) -> str | None:
    url = entry.get("thumbnail")
    if not isinstance(url, str):
        return None
    source, output = root / "cover-input", root / "cover.jpg"
    previous_timeout = downloader.params.get("socket_timeout")
    try:
        downloader.params["socket_timeout"] = 5
        # PublicDownloader validates redirects and pins public DNS connections.
        with downloader.urlopen(
            Request(
                validate_url(url),
                headers=entry.get("http_headers") or {},
                extensions={"timeout": 5},
            )
        ) as response:
            content = response.read(2_000_001)
        if len(content) > 2_000_000 or not content.startswith(
            (b"\xff\xd8\xff", b"\x89PNG", b"RIFF")
        ):
            return None
        source.write_bytes(content)
        result = subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-threads",
                "1",
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                str(source),
                "-frames:v",
                "1",
                "-vf",
                "scale=320:320:force_original_aspect_ratio=decrease",
                "-q:v",
                "4",
                "-fs",
                "128000",
                str(output),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        if result.returncode != 0 or not output.is_file():
            return None
        data = output.read_bytes()
        if (
            not data.startswith(b"\xff\xd8\xff")
            or not data.endswith(b"\xff\xd9")
            or len(data) > 128000
        ):
            return None
        return base64.b64encode(data).decode("ascii")
    except Exception:
        # Optional artwork cannot trigger another media send.
        return None
    finally:
        if previous_timeout is None:
            downloader.params.pop("socket_timeout", None)
        else:
            downloader.params["socket_timeout"] = previous_timeout
        source.unlink(missing_ok=True)
        output.unlink(missing_ok=True)
