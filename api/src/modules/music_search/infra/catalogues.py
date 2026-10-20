import asyncio
import json
import time

import aiohttp

from downloader_contracts.music import MusicTrack
from src.modules.sources.public import PublicResolver


async def public_json(url: str, params: dict) -> dict | list:
    connector = aiohttp.TCPConnector(
        resolver=PublicResolver(), use_dns_cache=False, limit=1
    )
    async with aiohttp.ClientSession(
        connector=connector,
        timeout=aiohttp.ClientTimeout(total=7, sock_connect=3),
        headers={
            "User-Agent": "PapilioDownloader/0.2 (+https://github.com/stupidprogrammer4/papilio-downloader)",
            "Accept": "application/json",
        },
        trust_env=False,
    ) as client:
        async with client.get(
            url, params=params, allow_redirects=False
        ) as response:
            response.raise_for_status()
            try:
                data = await response.content.readexactly(256001)
            except asyncio.IncompleteReadError as result:
                data = result.partial
            if len(data) > 256000:
                raise ValueError("catalogue_response_too_large")
            return json.loads(data)


class AppleCatalogue:
    async def search(self, query: str) -> list[MusicTrack]:
        result = await public_json(
            "https://itunes.apple.com/search",
            {"term": query, "entity": "song", "limit": 5},
        )
        if not isinstance(result, dict):
            raise ValueError("catalogue_unavailable")
        return [
            MusicTrack(
                title=str(row["trackName"])[:500],
                artist=str(row["artistName"])[:500],
                album=str(row["collectionName"])[:500]
                if row.get("collectionName")
                else None,
                duration=row["trackTimeMillis"] / 1000
                if row.get("trackTimeMillis")
                else None,
                provider="itunes",
                provider_id=str(row["trackId"]),
                url=row.get("trackViewUrl"),
            )
            for row in result.get("results", [])[:5]
            if row.get("trackName")
            and row.get("artistName")
            and row.get("trackId")
        ]


class MusicBrainzCatalogue:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.last_request = 0.0

    async def search(self, query: str) -> list[MusicTrack]:
        async with asyncio.timeout(8):
            async with self.lock:
                delay = max(0, 1.1 - (time.monotonic() - self.last_request))
                if delay:
                    await asyncio.sleep(delay)
                self.last_request = time.monotonic()
                result = await public_json(
                    "https://musicbrainz.org/ws/2/recording/",
                    {"query": query, "fmt": "json", "limit": 5},
                )
        if not isinstance(result, dict):
            raise ValueError("catalogue_unavailable")
        return [
            MusicTrack(
                title=str(row["title"])[:500],
                artist=", ".join(
                    str(
                        credit.get("name")
                        or credit.get("artist", {}).get("name")
                        or ""
                    )
                    for credit in row.get("artist-credit", [])
                )[:500],
                duration=row["length"] / 1000 if row.get("length") else None,
                provider="musicbrainz",
                provider_id=str(row["id"]),
                url="https://musicbrainz.org/recording/" + str(row["id"]),
            )
            for row in result.get("recordings", [])[:5]
            if row.get("title") and row.get("artist-credit")
        ]
