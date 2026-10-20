import asyncio
import json

import aiohttp

from downloader_contracts.music import LyricsQuery, LyricsView
from src.modules.sources.public import PublicResolver


class LRCLib:
    def __init__(self):
        self.slots = asyncio.Semaphore(2)

    async def get(self, query: LyricsQuery) -> LyricsView:
        params: dict[str, str | int] = {
            "track_name": query.title,
            "artist_name": query.artist,
        }
        if query.duration:
            params["duration"] = round(query.duration)
        try:
            async with asyncio.timeout(8), self.slots:
                connector = aiohttp.TCPConnector(
                    resolver=PublicResolver(), use_dns_cache=False, limit=1
                )
                async with aiohttp.ClientSession(
                    connector=connector,
                    timeout=aiohttp.ClientTimeout(total=7),
                    trust_env=False,
                    headers={"User-Agent": "PapilioDownloader/0.2"},
                ) as client:
                    async with client.get(
                        "https://lrclib.net/api/get",
                        params=params,
                        allow_redirects=False,
                    ) as response:
                        if response.status == 404:
                            return LyricsView(
                                title=query.title,
                                artist=query.artist,
                                status="not_found",
                            )
                        response.raise_for_status()
                        try:
                            data = await response.content.readexactly(128001)
                        except asyncio.IncompleteReadError as result:
                            data = result.partial
                        if len(data) > 128000:
                            raise ValueError("lyrics_too_large")
                        payload = json.loads(data)
            return LyricsView(
                title=payload.get("trackName") or "",
                artist=payload.get("artistName") or "",
                text=payload.get("plainLyrics"),
                synced=payload.get("syncedLyrics"),
                instrumental=bool(payload.get("instrumental")),
                status="found",
            )
        except (aiohttp.ClientError, TimeoutError, ValueError, TypeError):
            return LyricsView(
                title=query.title, artist=query.artist, status="unavailable"
            )
