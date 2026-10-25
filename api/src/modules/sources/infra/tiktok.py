"""Public TikTok resolver using the guarded extractor HTTP client."""

import json
from datetime import UTC, datetime
from urllib.parse import urlencode

from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.urls import validate_url


def tiktok(downloader, url: str, endpoint: str) -> dict:
    if source_platform(url) != "tiktok":
        raise ValueError("unsupported_source")
    validate_url(endpoint)
    from yt_dlp.networking.common import Request
    from yt_dlp.networking.exceptions import HTTPError, TransportError

    try:
        with downloader.urlopen(
            Request(
                endpoint,
                data=urlencode({"url": url, "hd": "0"}).encode(),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        ) as result:
            payload = result.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError("source_unavailable")
        response = json.loads(payload)
    except (HTTPError, TransportError, OSError) as error:
        code = (
            "unsafe_url"
            if "unsafe_url" in str(error)
            else "source_unavailable"
        )
        raise ValueError(code) from None
    except json.JSONDecodeError:
        raise ValueError("source_unavailable") from None
    if not isinstance(response, dict) or response.get("code") != 0:
        raise ValueError("source_unavailable")
    data = response.get("data")
    if (
        not isinstance(data, dict)
        or not data.get("play")
        or data.get("images")
    ):
        raise ValueError("source_unavailable")
    media_url = validate_url(data["play"])
    author = data.get("author") or {}
    timestamp = data.get("create_time")
    return {
        "id": str(data.get("id") or data.get("aweme_id") or "tiktok"),
        "title": data.get("title") or "TikTok video",
        "description": data.get("title"),
        "duration": data.get("duration"),
        "uploader": author.get("nickname"),
        "uploader_id": author.get("unique_id"),
        "view_count": data.get("play_count"),
        "like_count": data.get("digg_count"),
        "comment_count": data.get("comment_count"),
        "repost_count": data.get("share_count"),
        "thumbnail": data.get("cover"),
        "upload_date": datetime.fromtimestamp(timestamp, UTC).strftime(
            "%Y%m%d"
        )
        if isinstance(timestamp, int) and timestamp > 0
        else None,
        "webpage_url": url,
        "formats": [
            {
                "format_id": "public-play",
                "url": media_url,
                "ext": "mp4",
                "vcodec": "h264",
                "acodec": "aac",
                "filesize": data.get("size"),
            }
        ],
    }
