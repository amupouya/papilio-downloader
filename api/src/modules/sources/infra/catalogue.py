import asyncio
import json
import os
import signal
import sys
import tempfile

from src.modules.sources.domain.catalogue import Track, TrackCollection
from src.modules.sources.domain.collections import spotify_collection
from src.modules.sources.domain.urls import validate_url


class CatalogueProcess:
    async def collection(self, url: str) -> TrackCollection:
        validate_url(url)
        if not spotify_collection(url):
            raise ValueError("spotify_unavailable")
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
                                "catalogue_only": True,
                            }
                        ).encode()
                    )
                if process.returncode or len(output) > 2_000_000:
                    raise ValueError("spotify_unavailable")
                result = json.loads(output)
                if result.get("error"):
                    raise ValueError(result["error"])
                tracks = tuple(
                    Track(
                        t["title"],
                        tuple(t["artists"]),
                        t["duration"],
                        validate_url(t["url"]),
                    )
                    for t in result["tracks"]
                )
                if not tracks:
                    raise ValueError("incomplete_catalogue")
                return TrackCollection(result["title"], tracks)
            except TimeoutError:
                raise ValueError("spotify_unavailable") from None
            finally:
                if process.returncode is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    await process.wait()
