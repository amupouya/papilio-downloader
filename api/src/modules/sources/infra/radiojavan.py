"""Bounded source metadata adapter; uses the child HTTP boundary."""

import json
import re
from typing import Any
from urllib.parse import urlencode, urlsplit

from src.modules.sources.domain.urls import validate_url


def radiojavan(client: Any, url: str) -> dict[str, Any] | None:
    """Read public records without guessing CDN paths or other songs."""
    from yt_dlp.networking.common import Request

    canonical = url
    if (urlsplit(url).hostname or "").lower() == "rj.app":
        with client.urlopen(url) as response:
            canonical = validate_url(response.url)
    parts = urlsplit(canonical)
    match = re.fullmatch(
        r"/(?:mp3s/|videos/)?(mp3|song|podcast|video|playlist)/(?:mp3/)?([^/]+)/?",
        parts.path,
    )
    if not match:
        raise ValueError("unsupported_source")
    kind = "mp3" if match[1] == "song" else match[1]
    endpoint_kind = "mp3_playlist" if kind == "playlist" else kind
    endpoint = (
        "https://www.radiojavan.com/api2/"
        + endpoint_kind
        + "?"
        + urlencode({"id": match[2]})
    )
    with client.urlopen(Request(endpoint)) as response:
        body = response.read(2_000_001)
    if len(body) > 2_000_000:
        raise ValueError("collection_unsupported")
    data = json.loads(body)
    if kind == "playlist":
        # This public endpoint returns the complete ordered array, rather
        # than the preview embedded in a page. Never slice its response.
        if isinstance(data, list):
            rows, count = data, len(data)
        elif isinstance(data, dict):
            rows = data.get("mp3s")
            count = data.get("total_count") or data.get("count")
        else:
            raise ValueError("incomplete_catalogue")
        if (
            not isinstance(rows, list)
            or type(count) is not int
            or count != len(rows)
        ):
            raise ValueError("incomplete_catalogue")
        if not 0 < count <= 50:
            raise ValueError("collection_unsupported")
    else:
        if not isinstance(data, dict) or not data.get("link"):
            raise ValueError("source_unavailable")
        rows = [data]
    entries = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("link"):
            raise ValueError("incomplete_catalogue")
        link = validate_url(row["link"])
        extension = urlsplit(link).path.lower().rsplit(".", 1)[-1]
        video = kind == "video"
        if extension not in ({"mp4", "m4v"} if video else {"mp3"}):
            raise ValueError("unsupported_source")
        entries.append(
            {
                "id": str(row.get("id") or row.get("permlink") or match[2]),
                "title": str(row.get("title") or row.get("song") or match[2]),
                "url": link,
                "ext": extension,
                "vcodec": None if video else "none",
                "acodec": None if video else "mp3",
                "duration": row.get("duration"),
                "artist": row.get("artist"),
                "album": row.get("album"),
                "description": row.get("description"),
                "like_count": row.get("likes"),
                "view_count": row.get("plays"),
                "thumbnail": row.get("photo_large") or row.get("photo"),
                "protocol": "https",
            }
        )
    return {
        "id": match[2],
        "title": str(data.get("title") or match[2])
        if isinstance(data, dict)
        else match[2],
        "entries": entries,
    }
