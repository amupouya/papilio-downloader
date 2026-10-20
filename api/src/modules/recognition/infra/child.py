"""Bounded audio decoding and recognition; never imported by API processes."""

import asyncio
import hashlib
import hmac
import json
import resource
import subprocess
import sys
import tempfile
from pathlib import Path

from downloader_contracts.music import MusicTrack
from src.modules.sources.public import input_container, install_public_network


async def recognize(
    path: Path, checksum: Path, seconds: int
) -> MusicTrack | None:
    from aiohttp_retry import ExponentialRetry
    from shazamio import Shazam
    from shazamio.client import HTTPClient

    if path.is_symlink() or checksum.is_symlink():
        raise ValueError("incomplete_file")
    with path.open("rb") as source:
        container = input_container(source.read(4096))
        source.seek(0)
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if container is None or not hmac.compare_digest(
        digest, checksum.read_text().strip()
    ):
        raise ValueError("incomplete_file")
    with tempfile.TemporaryDirectory(
        prefix="recognition-", dir=path.parent
    ) as directory:
        sample = Path(directory) / "sample.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-threads",
                "1",
                "-protocol_whitelist",
                "file",
                "-f",
                container,
                "-i",
                str(path),
                "-map",
                "0:a:0",
                "-vn",
                "-t",
                str(seconds),
                "-ac",
                "1",
                "-ar",
                "16000",
                "-c:a",
                "pcm_s16le",
                str(sample),
            ],
            check=True,
            capture_output=True,
            timeout=10,
        )
        async with asyncio.timeout(15):
            result = await Shazam(
                segment_duration_seconds=seconds,
                http_client=HTTPClient(ExponentialRetry(attempts=1)),
            ).recognize(str(sample))
        track = result.get("track")
        if not track:
            return None
        return MusicTrack(
            title=str(track["title"])[:500],
            artist=str(track["subtitle"])[:500],
            provider="shazam",
            provider_id=str(track["key"])[:100],
            isrc=str(track["isrc"])[:32] if track.get("isrc") else None,
            url=str(track["url"])[:2048] if track.get("url") else None,
        )


def main():
    resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1_000_000, 1_000_000))
    resource.setrlimit(resource.RLIMIT_NOFILE, (96, 96))
    install_public_network()
    try:
        seconds = int(sys.argv[3])
        if not 4 <= seconds <= 12:
            raise ValueError("invalid_sample_duration")
        track = asyncio.run(
            recognize(Path(sys.argv[1]), Path(sys.argv[2]), seconds)
        )
        print(
            json.dumps(
                {"track": track.model_dump(mode="json") if track else None}
            )
        )
    except Exception:
        print(json.dumps({"error": "recognition_unavailable"}))


if __name__ == "__main__":
    main()
