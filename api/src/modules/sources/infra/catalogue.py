import asyncio
import json
import os
import signal
import sys
import tempfile

from downloader_contracts.media import MediaMetadata
from downloader_contracts.music import MusicTrack
from src.modules.sources.domain.catalogue import Track, TrackCollection
from src.modules.sources.domain.collections import spotify_collection
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.urls import validate_url


class CatalogueProcess:
    def __init__(self, slots: asyncio.Semaphore | None = None):
        self.slots = slots if slots is not None else asyncio.Semaphore(1)

    async def search_music(self, query: str) -> list[MusicTrack]:
        async with self.slots:
            result = await self._request(
                "https://soundcloud.com/", False, query[:200]
            )
        return [MusicTrack.model_validate(row) for row in result["tracks"]]

    async def describe(self, url: str) -> MediaMetadata | None:
        validate_url(url)
        if source_platform(url) != "spotify" or "/track/" not in url:
            return None
        try:
            async with asyncio.timeout(12), self.slots:
                return MediaMetadata.model_validate(
                    await self._request(url, True)
                )
        except (OSError, ValueError, TimeoutError):
            return None

    async def collection(self, url: str) -> TrackCollection:
        validate_url(url)
        if not spotify_collection(url):
            raise ValueError("spotify_unavailable")
        result = await self._request(url, False)
        tracks = tuple(
            Track(
                t["title"],
                tuple(t["artists"]),
                t["duration"],
                validate_url(t["url"]),
                t.get("album"),
                t.get("cover_url"),
            )
            for t in result["tracks"]
        )
        if not tracks:
            raise ValueError("incomplete_catalogue")
        return TrackCollection(result["title"], tracks)

    async def _request(
        self, url: str, metadata_only: bool, music_query: str | None = None
    ) -> dict:
        with tempfile.TemporaryDirectory(
            prefix="papilio-catalogue-"
        ) as directory:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "src.modules.sources.infra.extract_child",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                start_new_session=True,
                env={
                    key: os.environ[key]
                    for key in (
                        "PATH",
                        "PYTHONPATH",
                        "SSL_CERT_FILE",
                        "PYTHONDONTWRITEBYTECODE",
                    )
                    if key in os.environ
                },
                limit=2_000_000,
            )
            try:
                async with asyncio.timeout(45):
                    output, _ = await process.communicate(
                        json.dumps(
                            {
                                "url": url,
                                "root": directory,
                                "max_bytes": 2_000_000,
                                "catalogue_only": not metadata_only,
                                "metadata_only": metadata_only,
                                "music_query": music_query,
                            }
                        ).encode()
                    )
                if process.returncode or len(output) > 2_000_000:
                    raise ValueError("spotify_unavailable")
                result = json.loads(output)
                if result.get("error"):
                    raise ValueError(result["error"])
                return result
            except TimeoutError:
                raise ValueError("spotify_unavailable") from None
            finally:
                if process.returncode is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    await process.wait()
