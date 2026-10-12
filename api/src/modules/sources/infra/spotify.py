"""Guest metadata and bounded alternative-source catalogue queries."""

import json
import re
from collections.abc import Callable
from typing import Literal
from urllib.parse import urlsplit

from src.modules.sources.domain.catalogue import Candidate, Track
from src.modules.sources.domain.urls import validate_url


class SpotifyCatalogue:
    def __init__(self, downloader: Callable):
        self.downloader = downloader

    def track(self, url: str) -> Track:
        validate_url(url)
        parts = urlsplit(url)
        if (parts.hostname or "").lower() == "spotify.link":
            with self.downloader() as client:
                with client.urlopen(url) as response:
                    url = validate_url(response.url)
            parts = urlsplit(url)
        if (parts.hostname or "").lower() != "open.spotify.com":
            raise ValueError("spotify_unavailable")
        match = re.fullmatch(
            r"/(?:intl-[a-z]+/)?track/([A-Za-z0-9]{22})", parts.path
        )
        if not match:
            raise ValueError("spotify_unavailable")
        endpoint = "https://open.spotify.com/embed/track/" + match[1]
        with self.downloader() as client:
            with client.urlopen(endpoint) as response:
                html = response.read(2_000_001)
        if len(html) > 2_000_000:
            raise ValueError("spotify_unavailable")
        data = re.search(
            rb'<script\b[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>',
            html,
            flags=re.DOTALL,
        )
        if data is None:
            raise ValueError("spotify_unavailable")
        entity = json.loads(data[1])["props"]["pageProps"]["state"]["data"][
            "entity"
        ]
        if entity.get("type") != "track":
            raise ValueError("spotify_unavailable")
        return Track(
            str(entity["name"])[:200],
            tuple(str(a["name"])[:100] for a in entity["artists"]),
            float(entity["duration"]) / 1000,
        )

    def search(
        self, track: Track, source: Literal["youtube", "soundcloud"]
    ) -> list[Candidate]:
        query = (" ".join(track.artists) + " " + track.title)[:300]
        prefix = {"youtube": "ytsearch3:", "soundcloud": "scsearch3:"}[source]
        return self._search(prefix + query)

    def _search(self, query: str) -> list[Candidate]:
        try:
            with self.downloader() as client:
                result = client.extract_info(query, download=False)
            candidates = []
            for item in (result or {}).get("entries", []):
                url = item.get("webpage_url") or item.get("url") or ""
                if re.fullmatch(r"[A-Za-z0-9_-]{11}", url):
                    url = "https://www.youtube.com/watch?v=" + url
                validate_url(url)
                host = (urlsplit(url).hostname or "").lower()
                if host not in {
                    "www.youtube.com",
                    "youtube.com",
                    "soundcloud.com",
                }:
                    continue
                candidates.append(
                    Candidate(
                        str(item.get("title") or ""),
                        str(item.get("artist") or item.get("uploader") or ""),
                        float(item.get("duration") or 0),
                        url,
                        bool(item.get("is_drm")),
                    )
                )
            return candidates
        except Exception:
            return []
