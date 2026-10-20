"""Guest metadata and bounded alternative-source catalogue queries."""

import base64
import json
import math
import re
from collections.abc import Callable
from typing import Literal
from urllib.parse import urlsplit

from src.modules.sources.domain.catalogue import (
    Candidate,
    Track,
    TrackCollection,
    recording_identity,
)
from src.modules.sources.domain.urls import validate_url


class SpotifyCatalogue:
    def __init__(self, downloader: Callable):
        self.downloader = downloader

    @staticmethod
    def artwork(entity: dict) -> str | None:
        if not isinstance(entity, dict):
            return None
        cover = entity.get("coverArt")
        images = cover.get("sources") if isinstance(cover, dict) else None
        if not isinstance(images, list):
            visual = entity.get("visualIdentity")
            images = visual.get("image") if isinstance(visual, dict) else None
        if not isinstance(images, list):
            return None
        images = [
            i
            for i in images
            if isinstance(i, dict) and isinstance(i.get("url"), str)
        ]
        if not images:
            return None
        return max(
            images,
            key=lambda i: (
                i.get("width", i.get("maxWidth", 0))
                if isinstance(i.get("width", i.get("maxWidth", 0)), int)
                else 0
            ),
        )["url"]

    @staticmethod
    def album_name(entity: dict, key: str) -> str | None:
        album = entity.get(key)
        if isinstance(album, dict) and isinstance(album.get("name"), str):
            return album["name"][:1000]
        return None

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
            "https://open.spotify.com/track/" + match[1],
            album=self.album_name(entity, "album"),
            cover_url=self.artwork(entity),
        )

    def collection(self, url: str) -> TrackCollection:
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
            r"/(?:intl-[a-z]+/)?(track|playlist|album)/([A-Za-z0-9]{22})",
            parts.path,
        )
        if not match:
            raise ValueError("spotify_unavailable")
        if match[1] == "track":
            track = self.track(url)
            return TrackCollection(track.title, (track,))
        kind = match[1]
        endpoint = "https://open.spotify.com/" + kind + "/" + match[2]
        # Spotify's public server-rendered catalogue is served to this
        # non-browser HTTP profile. Browser HTML omits the initial state.
        # Import after the extraction process installs its network boundary.
        from yt_dlp.networking.common import Request

        request = Request(
            endpoint, headers={"User-Agent": "Python-urllib/3.13"}
        )
        with self.downloader() as client:
            with client.urlopen(request) as response:
                html = response.read(2_000_001)
        if len(html) > 2_000_000:
            raise ValueError("collection_unsupported")
        block = re.search(
            rb'<script\b[^>]*\bid="initialState"[^>]*>(.*?)</script>',
            html,
            flags=re.DOTALL,
        )
        if block is None:
            raise ValueError("spotify_unavailable")
        try:
            state = json.loads(base64.b64decode(block[1], validate=True))
            entity = state["entities"]["items"][
                "spotify:" + kind + ":" + match[2]
            ]
            content = entity["tracksV2" if kind == "album" else "content"]
            count = content["totalCount"]
            if type(count) is not int or count <= 0:
                raise ValueError("incomplete_catalogue")
            rows = content["items"]
            if kind == "album" and (
                content["pagingInfo"]["offset"] != 0
                or content["pagingInfo"]["nextOffset"] is not None
            ):
                raise ValueError("incomplete_catalogue")
            if len(rows) != count:
                if kind == "playlist":
                    return self.playlist_embed(match[2], rows, count)
                raise ValueError("incomplete_catalogue")
            tracks = (
                self.album_tracks(rows)
                if kind == "album"
                else tuple(self.playlist_track(row) for row in rows)
            )
            return TrackCollection(str(entity["name"])[:200], tracks)
        except (KeyError, TypeError, json.JSONDecodeError):
            raise ValueError("spotify_unavailable") from None

    def playlist_embed(
        self, identity: str, prefix: list[dict], count: int
    ) -> TrackCollection:
        with self.downloader() as client:
            with client.urlopen(
                "https://open.spotify.com/embed/playlist/" + identity
            ) as response:
                html = response.read(2_000_001)
        block = re.search(
            rb'<script\b[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>',
            html,
            flags=re.DOTALL,
        )
        if len(html) > 2_000_000 or block is None:
            raise ValueError("incomplete_catalogue")
        try:
            entity = json.loads(block[1])["props"]["pageProps"]["state"][
                "data"
            ]["entity"]
            rows = entity["trackList"]
            if (
                entity["type"] != "playlist"
                or entity["uri"] != "spotify:playlist:" + identity
                or len(rows) != count
                or [row["uri"] for row in rows[: len(prefix)]]
                != [row["itemV2"]["data"]["uri"] for row in prefix]
            ):
                raise ValueError("incomplete_catalogue")
            tracks = []
            for row in rows:
                duration = float(row["duration"]) / 1000
                if (
                    not re.fullmatch(
                        r"spotify:track:[A-Za-z0-9]{22}", row["uri"]
                    )
                    or not row["title"]
                    or not row["subtitle"]
                    or not math.isfinite(duration)
                    or duration <= 0
                ):
                    raise ValueError("incomplete_catalogue")
                tracks.append(
                    Track(
                        str(row["title"])[:200],
                        (str(row["subtitle"])[:300],),
                        duration,
                        "https://open.spotify.com/track/"
                        + row["uri"].split(":")[-1],
                    )
                )
            return TrackCollection(str(entity["name"])[:200], tuple(tracks))
        except (KeyError, TypeError, json.JSONDecodeError):
            raise ValueError("incomplete_catalogue") from None

    @classmethod
    def album_tracks(cls, rows: list[dict]) -> tuple[Track, ...]:
        ordered = []
        positions: dict[int, set[int]] = {}
        for row in rows:
            item = row["track"]
            disc, number = item["discNumber"], item["trackNumber"]
            if (
                type(disc) is not int
                or type(number) is not int
                or min(disc, number) < 1
            ):
                raise ValueError("incomplete_catalogue")
            seen = positions.setdefault(disc, set())
            if number in seen:
                raise ValueError("incomplete_catalogue")
            seen.add(number)
            track = cls.playlist_track({"itemV2": {"data": item}})
            ordered.append((disc, number, track))
        if any(
            numbers != set(range(1, len(numbers) + 1))
            for numbers in positions.values()
        ):
            raise ValueError("incomplete_catalogue")
        return tuple(
            track for _, _, track in sorted(ordered, key=lambda row: row[:2])
        )

    @staticmethod
    def playlist_track(row: dict) -> Track:
        try:
            item = row["itemV2"]["data"]
            if item["__typename"] != "Track" or not re.fullmatch(
                r"spotify:track:[A-Za-z0-9]{22}", item["uri"]
            ):
                raise ValueError("incomplete_catalogue")
            duration = float(item["duration"]["totalMilliseconds"]) / 1000
            artists = tuple(
                str(a["profile"]["name"])[:100]
                for a in item["artists"]["items"]
            )
            title = str(item["name"])[:200]
            if (
                not title
                or not artists
                or not math.isfinite(duration)
                or duration <= 0
            ):
                raise ValueError("incomplete_catalogue")
            return Track(
                title,
                artists,
                duration,
                "https://open.spotify.com/track/" + item["uri"].split(":")[-1],
                album=SpotifyCatalogue.album_name(item, "albumOfTrack"),
                cover_url=SpotifyCatalogue.artwork(
                    item.get("albumOfTrack") or {}
                ),
            )
        except (KeyError, TypeError):
            raise ValueError("incomplete_catalogue") from None

    def search(
        self, track: Track, source: Literal["youtube", "soundcloud"]
    ) -> list[Candidate]:
        title, _ = recording_identity(track)
        query = (" ".join(track.artists) + " " + title)[:300]
        prefix = {"youtube": "ytsearch10:", "soundcloud": "scsearch10:"}[
            source
        ]
        return self._search(prefix + query)

    def search_music(self, query: str) -> list[Candidate]:
        return self._search("scsearch10:" + query[:200], strict=True)

    def _search(self, query: str, *, strict: bool = False) -> list[Candidate]:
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
                        str(
                            item.get("artist")
                            or ", ".join(item.get("artists") or [])
                            or item.get("uploader")
                            or ""
                        ),
                        float(item.get("duration") or 0),
                        url,
                        bool(item.get("is_drm")),
                    )
                )
            return candidates
        except Exception:
            if strict:
                raise ValueError("music_source_unavailable") from None
            return []
