"""Bounded extractor child. Receives one private JSON request on stdin."""

import hashlib
import json
import resource
import subprocess
import sys
from itertools import islice
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit
from zipfile import ZIP_STORED, ZipFile

from src.modules.sources.domain.urls import safe_filename, validate_url
from src.modules.sources.infra.formats import BudgetFormats
from src.modules.sources.infra.network import install_public_network
from src.modules.sources.infra.progress import ExtractionProgress


class QuietLog:
    def debug(self, *args):
        pass

    def warning(self, *args):
        pass

    def error(self, *args):
        pass


def main() -> dict:
    request = json.load(sys.stdin)
    url = validate_url(request["url"])
    root = Path(request["root"])
    limit = request["max_bytes"]
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
    resource.setrlimit(resource.RLIMIT_CPU, (150, 150))
    install_public_network()
    # Import after installing the socket boundary. Only the stdlib HTTP handler
    # is enabled. External network downloaders are absent.
    from yt_dlp import YoutubeDL
    from yt_dlp.networking._urllib import UrllibRH

    class PublicDownloader(YoutubeDL):
        @property
        def _request_director(self):
            if not hasattr(self, "public_director"):
                # The library annotation expects instances; implementation
                # actually instantiates handler classes (verified at this pin).
                self.public_director = self.build_request_director(
                    cast(Any, [UrllibRH])
                )
            return self.public_director

        def urlopen(self, req):
            url = req if isinstance(req, str) else getattr(req, "url", None)
            if url is None:
                url = cast(Any, req).get_full_url()
            validate_url(url)
            return super().urlopen(req)

    def check(info, *, incomplete=False):
        if info.get("is_live") or info.get("live_status") == "is_live":
            raise ValueError("unsupported_source")
        if info.get("availability") in {
            "premium_only",
            "subscriber_only",
            "needs_auth",
        }:
            raise ValueError("login_required")
        if info.get("is_drm"):
            raise ValueError("unsupported_source")
        return None

    options = {
        "logger": QuietLog(),
        "quiet": True,
        "no_warnings": True,
        "cachedir": False,
        "proxy": "",
        "socket_timeout": 12,
        "retries": 1,
        "fragment_retries": 1,
        "extractor_retries": 1,
        "noplaylist": urlsplit(url).path.rstrip("/") != "/playlist",
        "skip_download": True,
        "format": "bv*[height<=480]+ba/b[height<=480]/ba/b",
        "outtmpl": str(root / "media.%(ext)s"),
        "max_filesize": limit,
        "match_filter": check,
        "hls_prefer_native": True,
        "concurrent_fragment_downloads": 1,
        "merge_output_format": "mp4",
        "postprocessor_args": {
            "merger+ffmpeg_i": ["-protocol_whitelist", "file,crypto,data"]
        },
        "overwrites": False,
        "js_runtimes": {"deno": {}},
        "remote_components": [],
    }
    with PublicDownloader(cast(Any, options)) as downloader:
        info: dict[str, Any] = cast(
            Any, downloader.extract_info(url, download=False)
        )
        if not info:
            raise ValueError("source_unavailable")
        entries = list(islice(info.get("entries") or [info], 51))
        if not entries or len(entries) > 50:
            raise ValueError("collection_unsupported")
        for index, entry in enumerate(entries):
            if entry.get("formats"):
                selector = BudgetFormats(
                    limit // len(entries), entry.get("duration")
                )
                cast(Any, downloader).format_selector = selector
                entry.pop("requested_formats", None)
                entry.pop("requested_downloads", None)
                entry.pop("filesize", None)
                entry.pop("filesize_approx", None)
                entries[index] = cast(
                    Any,
                    downloader.process_ie_result(
                        cast(Any, entry), download=False
                    ),
                )
        outputs = []
        progress = ExtractionProgress(
            root, entries, str(info.get("title") or "دانلود شما")
        )
        cast(Any, downloader).add_progress_hook(progress.hook)
        total = 0
        for index, entry in enumerate(entries, 1):
            progress.current = index - 1
            check(entry)
            for selected in entry.get("requested_formats") or [entry]:
                if selected.get("protocol") not in {
                    "http",
                    "https",
                    "m3u8_native",
                    "http_dash_segments",
                }:
                    raise ValueError("unsupported_source")
                if source_url := selected.get("url"):
                    validate_url(source_url)
            template = str(root / f"media-{index}.%(ext)s")
            cast(Any, downloader.params)["outtmpl"] = {"default": template}
            cast(Any, downloader.params)["skip_download"] = False
            downloader.process_info(cast(Any, entry))
            files = [
                p
                for p in root.glob(f"media-{index}.*")
                if p.is_file() and p.suffix not in {".part", ".ytdl"}
            ]
            if len(files) != 1:
                raise ValueError("incomplete_file")
            path = files[0]
            total += path.stat().st_size
            if not path.stat().st_size or total > limit:
                raise ValueError("too_large")
            verify_media(path, entry.get("duration"))
            progress.verified(index - 1)
            outputs.append(path)
    if len(outputs) == 1:
        path = outputs[0]
    else:
        path = root / "collection.zip"
        with ZipFile(path, "x", compression=ZIP_STORED) as archive:
            for item in outputs:
                archive.write(item, arcname=item.name)
        with ZipFile(path) as archive:
            if archive.testzip() is not None or len(archive.infolist()) != len(
                entries
            ):
                raise ValueError("incomplete_file")
    size = path.stat().st_size
    if size > limit:
        raise ValueError("too_large")
    with path.open("rb") as source:
        checksum = hashlib.file_digest(source, "sha256").hexdigest()
    filename = safe_filename(
        "https://file.invalid/"
        + str(info.get("title") or "download")
        + path.suffix
    )
    return {
        "file": path.name,
        "bytes": size,
        "filename": filename,
        "sha256": checksum,
    }


def verify_media(path: Path, expected: float | None) -> None:
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,crypto,data",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        timeout=15,
        check=True,
    )
    media = json.loads(probe.stdout)
    if not media.get("streams"):
        raise ValueError("incomplete_file")
    duration = float(media.get("format", {}).get("duration") or 0)
    if expected and duration < float(expected) - max(
        2, float(expected) * 0.02
    ):
        raise ValueError("incomplete_file")


if __name__ == "__main__":
    try:
        result = main()
    except Exception as error:
        code = str(error)
        allowed = {
            "unsafe_url",
            "too_large",
            "login_required",
            "unsupported_source",
            "collection_unsupported",
            "incomplete_file",
            "source_unavailable",
        }
        if code not in allowed:
            text = code.lower()
            code = (
                "login_required"
                if any(
                    v in text
                    for v in ("log in", "login", "sign in", "cookies")
                )
                else "source_unavailable"
            )
        result = {"error": code}
    print(json.dumps(result), flush=True)
