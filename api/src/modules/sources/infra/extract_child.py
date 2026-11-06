"""Bounded extractor child. Receives one private JSON request on stdin."""

import base64
import hashlib
import json
import os
import resource
import shutil
import subprocess
import sys
from contextlib import nullcontext
from itertools import islice
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit
from uuid import uuid4
from zipfile import ZIP_STORED, ZipFile

from downloader_contracts.quality import DownloadProfile
from src.modules.sources.app.spotify import SpotifyResolution
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.urls import safe_media_filename, validate_url
from src.modules.sources.infra.covers import cover_snapshot
from src.modules.sources.infra.failures import failure_code, failure_diagnostic
from src.modules.sources.infra.formats import BudgetFormats
from src.modules.sources.infra.media import MEDIA_EXTENSIONS, normalize_media
from src.modules.sources.infra.metadata import public_metadata
from src.modules.sources.infra.network import install_public_network
from src.modules.sources.infra.pinterest import pinterest
from src.modules.sources.infra.progress import ExtractionProgress
from src.modules.sources.infra.radiojavan import radiojavan
from src.modules.sources.infra.spotify import SpotifyCatalogue
from src.modules.sources.infra.tiktok import tiktok
from src.modules.sources.infra.twitter import twitter


class QuietLog:
    def debug(self, *args):
        pass

    def warning(self, *args):
        pass

    def error(self, *args):
        pass


def main(*, native_http: bool = False, request: dict | None = None) -> dict:
    if request is None:
        request = cast(dict, json.load(sys.stdin))
    profile = DownloadProfile(request.get("profile", "auto"))
    root = Path(request["root"])
    limit = request["max_bytes"]
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit + 65536))
    resource.setrlimit(resource.RLIMIT_CPU, (150, 150))
    if request.get("normalize_file"):
        source = Path(request["normalize_file"])
        path = root / "input.dat"
        shutil.copyfile(source, path)
        original = str(request["filename"])

        def report_normalization(fraction: float):
            snapshot = {
                "bytes": source.stat().st_size,
                "percent": min(99, 90 + int(fraction * 9)),
                "basis": "bytes",
                "completed_items": 0,
                "total_items": 1,
            }
            temporary = root / "progress.tmp"
            temporary.write_text(json.dumps(snapshot))
            temporary.replace(root / "progress.json")

        path = normalize_media(
            path,
            limit,
            required=Path(original).suffix.lower() in MEDIA_EXTENSIONS,
            progress=report_normalization,
            profile=profile,
        )
        name = (
            original
            if path.suffix == ".dat"
            else safe_media_filename(Path(original).stem, path.suffix)
        )
        return artifact_result(path, limit, name)
    url = validate_url(request["url"])
    install_public_network()
    # Import after installing the socket boundary. Only the stdlib HTTP handler
    # is enabled. External network downloaders are absent.
    from yt_dlp import YoutubeDL
    from yt_dlp.networking._urllib import UrllibRH

    handler = UrllibRH
    if native_http:
        from src.modules.sources.infra.native_http import NativeHTTPRH

        class BoundedNativeRH(NativeHTTPRH):
            response_limit = limit + 65536

        handler = BoundedNativeRH

    class PublicDownloader(YoutubeDL):
        @property
        def _request_director(self):
            if not hasattr(self, "public_director"):
                # The library annotation expects instances; implementation
                # actually instantiates handler classes (verified at this pin).
                self.public_director = self.build_request_director(
                    cast(Any, [handler])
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
            "private",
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
        "format": "ba/b"
        if profile.audio_only
        else (
            f"bv*[height<={profile.max_height}]+ba/"
            f"b[height<={profile.max_height}]/b"
        ),
        "outtmpl": str(root / "media.%(ext)s"),
        "max_filesize": limit,
        "match_filter": check,
        "hls_prefer_native": True,
        "concurrent_fragment_downloads": request.get(
            "fragment_concurrency", 2
        ),
        "merge_output_format": "mp4",
        "postprocessor_args": {
            "merger+ffmpeg_i": ["-protocol_whitelist", "file,crypto,data"]
        },
        "overwrites": False,
        "js_runtimes": {"deno": {}},
        # Verified pinned Deno provider setting: reduce executable/JIT memory.
        "extractor_args": {
            "youtube-ejs": {
                "jitless": [
                    "true" if request.get("js_jitless", True) else "false"
                ]
            }
        },
        "remote_components": [],
    }
    if request.get("music_query"):
        query = str(request["music_query"])[:200]
        # Search metadata first; one unavailable recording must not abort
        # discovery or fetch formats for every result before selection.
        options["extract_flat"] = "in_playlist"
        catalogue = SpotifyCatalogue(
            lambda: PublicDownloader(cast(Any, options))
        )
        candidates = catalogue.search_music(query)
        return {
            "tracks": [
                {
                    "title": candidate.title[:500],
                    "artist": candidate.artist[:500],
                    "duration": candidate.duration,
                    "url": candidate.url,
                    "provider": "soundcloud",
                    "provider_id": candidate.url[-100:],
                }
                for candidate in candidates
                if not candidate.protected
                and candidate.duration > 0
                and candidate.artist
            ]
        }
    if request.get("metadata_only"):
        if source_platform(url) != "spotify":
            raise ValueError("unsupported_source")
        options["socket_timeout"] = 3
        catalogue = SpotifyCatalogue(
            lambda: PublicDownloader(cast(Any, options))
        )
        track = catalogue.track(url)
        metadata = public_metadata(
            "spotify",
            {
                "title": track.title,
                "artist": ", ".join(track.artists),
                "uploader": ", ".join(track.artists),
                "artists": list(track.artists),
                "duration": track.duration,
                "album": track.album,
            },
        )
        with PublicDownloader(cast(Any, options)) as downloader:
            metadata["cover_jpeg"] = cover_snapshot(
                downloader, {"thumbnail": track.cover_url}, root
            )
        metadata["facts"]["cover_status"] = (
            "available"
            if metadata["cover_jpeg"]
            else "unavailable"
            if track.cover_url
            else "not_provided"
        )
        return metadata
    if request.get("catalogue_only"):
        from dataclasses import asdict

        catalogue = SpotifyCatalogue(
            lambda: PublicDownloader(cast(Any, options))
        )
        return asdict(catalogue.collection(url))
    host = (urlsplit(url).hostname or "").lower()
    if request.get("cookie_data") and host in {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "youtu.be",
        "open.spotify.com",
        "spotify.link",
        "spotify.com",
    }:
        cookies = base64.b64decode(request["cookie_data"], validate=True)
        if len(cookies) > 1_000_000:
            raise ValueError("source_auth_unavailable")
        private_copy = root / "youtube.cookies.txt"
        fd = os.open(private_copy, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as output:
            output.write(cookies)
        options["cookiefile"] = str(private_copy)
    spotify = (urlsplit(url).hostname or "").lower() in {
        "open.spotify.com",
        "spotify.link",
        "spotify.com",
    }
    attribution = None
    spotify_title = None
    spotify_entries: list[dict[str, Any]] | None = None
    if spotify:

        def catalogue_client():
            catalogue_options = {
                **options,
                "extract_flat": "in_playlist",
                "socket_timeout": 6,
            }
            if options.get("cookiefile"):
                cookie_copy = root / (str(uuid4()) + ".cookies.txt")
                shutil.copyfile(str(options["cookiefile"]), cookie_copy)
                cookie_copy.chmod(0o600)
                catalogue_options["cookiefile"] = str(cookie_copy)
            return PublicDownloader(cast(Any, catalogue_options))

        catalogue = SpotifyCatalogue(catalogue_client)
        collection = catalogue.collection(url)
        resolver = SpotifyResolution(
            catalogue,
            primary=request.get("spotify_primary_source", "soundcloud"),
            allow_fallback=(
                request.get("spotify_primary_source", "soundcloud")
                == "youtube"
                or bool(request.get("spotify_youtube_fallback", False))
            ),
        )
        options["format"] = "ba/b"
        spotify_entries = []
        spotify_title = collection.title

        def candidate_metadata(candidates, expected):
            for candidate in candidates:
                try:
                    with PublicDownloader(cast(Any, options)) as probe:
                        candidate_info = probe.extract_info(
                            candidate.url, download=False
                        )
                    if not candidate_info or candidate_info.get("is_drm"):
                        continue
                    if (
                        abs(
                            float(candidate_info.get("duration") or 0)
                            - expected
                        )
                        > 3
                    ):
                        continue
                    formats = [
                        f
                        for f in (candidate_info.get("formats") or [])
                        if not f.get("has_drm")
                        and "preview"
                        not in str(f.get("format_id", "")).lower()
                    ]
                    if not formats:
                        continue
                    candidate_info["formats"] = formats
                    return cast(Any, candidate_info), candidate.url
                except Exception:
                    continue
            return None, None

        for track in collection.tracks:
            resolution = resolver.resolve_track(track)
            entry, source = candidate_metadata(
                resolution.candidates, track.duration
            )
            if entry is None and resolution.fallback_source is not None:
                entry, source = candidate_metadata(
                    resolver.alternatives(track, resolution.fallback_source),
                    track.duration,
                )
            if entry is None or source is None:
                raise ValueError("matching_track_unavailable")
            entry["title"] = " - ".join(
                [", ".join(track.artists), track.title]
            )
            entry["papilio_source_url"] = source
            entry["papilio_catalogue_metadata"] = {
                "title": track.title,
                "artist": ", ".join(track.artists),
                "artists": list(track.artists),
                "duration": track.duration,
                "album": track.album,
            }
            entry["thumbnail"] = track.cover_url
            spotify_entries.append(entry)
        if len(spotify_entries) == 1:
            attribution = spotify_entries[0]["papilio_source_url"]
            spotify_title = spotify_entries[0]["title"]
    with PublicDownloader(cast(Any, options)) as downloader:
        social_info = None
        platform = source_platform(url)
        if platform == "tiktok" and request.get("tiktok_resolver_url"):
            try:
                social_info = tiktok(
                    downloader, url, request["tiktok_resolver_url"]
                )
            except ValueError as error:
                if str(error) != "source_unavailable":
                    raise
        if platform == "instagram":
            from src.modules.sources.infra.instagram import instagram

            social_info = instagram(downloader, url)
        elif platform == "pinterest":
            social_info = pinterest(downloader, url)
        elif platform == "twitter":
            social_info = twitter(downloader, url)
        elif platform == "radiojavan":
            social_info = radiojavan(downloader, url)
        if social_info is not None:
            raw_entries = social_info.get("entries") or [social_info]
            social_entries = []
            for entry in islice(raw_entries, 51):
                social_entries.append(
                    entry
                    if entry.get("papilio_image")
                    else cast(
                        Any,
                        downloader.process_ie_result(
                            cast(Any, entry), download=False
                        ),
                    )
                )
            social_info = {
                **social_info,
                "entries": social_entries,
            }
        info: dict[str, Any] = (
            {"title": spotify_title, "entries": spotify_entries}
            if spotify_entries is not None
            else social_info
            if social_info is not None
            else cast(Any, downloader.extract_info(url, download=False))
        )
        if not info:
            raise ValueError("source_unavailable")
        entries = list(islice(info.get("entries") or [info], 51))
        if not entries or len(entries) > 50:
            raise ValueError("collection_unsupported")
        for index, entry in enumerate(entries):
            if entry.get("papilio_image"):
                continue
            if entry.get("formats"):
                selector = BudgetFormats(
                    limit // len(entries),
                    entry.get("duration"),
                    audio_only=spotify or profile.audio_only,
                    max_height=profile.max_height,
                    prefer_quality=profile.value.startswith("v"),
                    require_video=source_platform(url) == "youtube"
                    and not spotify
                    and not profile.audio_only,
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
        members = []
        progress = ExtractionProgress(
            root, entries, str(info.get("title") or "دانلود شما")
        )
        cast(Any, downloader).add_progress_hook(progress.hook)
        total = 0
        for index, entry in enumerate(entries, 1):
            progress.current = index - 1
            check(entry)
            if entry.get("papilio_image") and profile.audio_only:
                raise ValueError("unsupported_source")
            if entry.get("papilio_image"):
                path = root / f"media-{index}.{entry['ext']}"
                download_image(
                    downloader, entry, path, limit - total, progress
                )
            else:
                path = download_media(
                    downloader,
                    entry,
                    root,
                    index,
                    limit - total,
                    spotify,
                    lambda fraction, current=index - 1: progress.processing(
                        current, fraction
                    ),
                    profile=profile,
                )
            total += path.stat().st_size
            if not path.stat().st_size or total > limit:
                raise ValueError("too_large")
            verify_media(path, entry.get("duration"))
            progress.verified(index - 1)
            outputs.append(path)
            metadata = public_metadata(
                platform or "direct",
                entry.get("papilio_catalogue_metadata", entry),
                None if spotify else info,
            )
            if path.suffix == ".mp4" or path.suffix == ".mp3":
                metadata["cover_jpeg"] = cover_snapshot(
                    downloader, entry, root
                )
                metadata["facts"]["cover_status"] = (
                    "available"
                    if metadata["cover_jpeg"]
                    else "unavailable"
                    if entry.get("thumbnail")
                    else "not_provided"
                )
            members.append(
                {
                    "archive_name": path.name,
                    "filename": safe_media_filename(
                        str(entry.get("title") or f"download-{index}"),
                        path.suffix,
                    ),
                    "bytes": path.stat().st_size,
                    "source_url": entry.get("papilio_source_url"),
                    "media": metadata,
                }
            )
    if len(outputs) == 1:
        path = outputs[0]
    else:
        path = root / "collection.zip"
        resource.setrlimit(
            resource.RLIMIT_FSIZE, (limit + 65536, limit + 65536)
        )
        with ZipFile(path, "x", compression=ZIP_STORED) as archive:
            for item in outputs:
                archive.write(item, arcname=item.name)
        with ZipFile(path) as archive:
            if archive.testzip() is not None or len(archive.infolist()) != len(
                entries
            ):
                raise ValueError("incomplete_file")
    filename = safe_media_filename(
        str(spotify_title or info.get("title") or "download"), path.suffix
    )
    result = artifact_result(
        path, limit + 65536 if len(outputs) > 1 else limit, filename
    )
    result["media"] = (
        members[0]["media"]
        if len(outputs) == 1
        else public_metadata(platform or "other", info)
    )
    if len(outputs) > 1:
        result["members"] = members
        result["filename"] = "collection"
    if attribution is not None:
        result["source_url"] = attribution
    return result


def download_image(
    downloader, entry: dict, path: Path, limit: int, progress
) -> None:
    size = 0
    from yt_dlp.networking import Request

    with (
        downloader.urlopen(
            Request(
                validate_url(entry["url"]),
                headers=entry.get("http_headers") or {},
            )
        ) as response,
        path.open("xb") as target,
    ):
        length = response.headers.get("Content-Length")
        expected = int(length) if length and length.isdigit() else None
        if expected is not None and expected > limit:
            raise ValueError("too_large")
        while chunk := response.read(65536):
            size += len(chunk)
            if size > limit:
                raise ValueError("too_large")
            target.write(chunk)
            progress.hook({"downloaded_bytes": size, "total_bytes": expected})
    if not size or (expected is not None and size != expected):
        raise ValueError("incomplete_file")
    with path.open("rb") as image:
        header = image.read(16)
    if not (
        header.startswith(b"\xff\xd8\xff")
        or header.startswith(b"\x89PNG\r\n\x1a\n")
        or (header.startswith(b"RIFF") and header[8:12] == b"WEBP")
    ):
        raise ValueError("incomplete_file")


def download_media(
    downloader,
    entry: dict,
    root: Path,
    index: int,
    limit: int,
    audio_only: bool,
    progress,
    profile: DownloadProfile = DownloadProfile.AUTO,
) -> Path:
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
    cast(Any, downloader.params)["max_filesize"] = limit
    downloader.process_info(cast(Any, entry))
    files = [
        p
        for p in root.glob(f"media-{index}.*")
        if p.is_file() and p.suffix not in {".part", ".ytdl"}
    ]
    if len(files) != 1:
        raise ValueError("incomplete_file")
    path = files[0]
    identity = entry.get("papilio_catalogue_metadata", entry)
    artist = identity.get("artist") or ", ".join(identity.get("artists") or [])
    if not artist and str(
        entry.get("extractor_key") or entry.get("extractor") or ""
    ).lower().startswith("soundcloud"):
        artist = identity.get("uploader")
    return normalize_media(
        path,
        limit,
        required=True,
        audio_only=audio_only or profile.audio_only,
        profile=profile,
        progress=progress,
        metadata={
            key: value
            for key, value in {
                "artist": artist,
                "title": identity.get("track") or identity.get("title"),
                "album": identity.get("album"),
            }.items()
            if isinstance(value, str) and value
        },
    )


def artifact_result(path: Path, limit: int, filename: str) -> dict:
    size = path.stat().st_size
    if size > limit:
        raise ValueError("too_large")
    with path.open("rb") as source:
        checksum = hashlib.file_digest(source, "sha256").hexdigest()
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
    if expected and duration < float(expected) - 2:
        raise ValueError("incomplete_file")


def run(*, native_http: bool = False):
    try:
        request = json.load(sys.stdin)
        stem = request.get("artifact_attempt")
        if stem is not None:
            # This isolated subprocess is its own composition root. Hold a
            # storage-owned lease even if its spawning worker exits/crashes.
            from src.modules.storage.public import ArtifactActivity

            scratch = Path(request["root"])
            if scratch.name != f"{stem}.work":
                raise ValueError("incomplete_file")
            lease = ArtifactActivity(scratch.parent).process_hold(
                stem[:36], stem[37:]
            )
        else:
            # Catalogue/metadata scratch is not an artifact attempt.
            lease = nullcontext()
        with lease:
            result = main(native_http=native_http, request=request)
    except Exception as error:
        result = {
            "error": failure_code(error),
            "diagnostic": failure_diagnostic(error),
        }
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    run()
