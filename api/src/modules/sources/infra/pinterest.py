"""Bounded source metadata adapter; uses the child HTTP boundary."""

import re
from typing import Any
from urllib.parse import urlsplit

from src.modules.sources.domain.urls import validate_url
from src.modules.sources.infra.images import original_image


def pinterest(client: Any, url: str) -> dict[str, Any]:
    # Import only after the child's socket boundary is installed.
    from yt_dlp.extractor.pinterest import PinterestIE

    canonical = url
    if (urlsplit(url).hostname or "").lower() == "pin.it":
        with client.urlopen(url) as response:
            canonical = validate_url(response.url)
    parts = urlsplit(canonical)
    host = (parts.hostname or "").lower().rstrip(".")
    if host != "pinterest.com" and not host.endswith(".pinterest.com"):
        raise ValueError("unsupported_source")
    match = re.fullmatch(r"/pin/(?:[^/]*--)?(\d+)(?:/sent)?/?", parts.path)
    if not match:
        raise ValueError("unsupported_source")
    extractor = PinterestIE(client)
    data = extractor._call_api(
        "Pin",
        match[1],
        {"field_set_key": "unauth_react_main_pin", "id": match[1]},
    )["data"]
    story = data.get("story_pin_data")
    pages = story.get("pages") if isinstance(story, dict) else None
    if data.get("carousel_data") or (
        isinstance(pages, list)
        and (
            len(pages) > 1
            or any(len(page.get("blocks") or []) > 1 for page in pages)
        )
    ):
        raise ValueError("unsupported_source")
    info = extractor._extract_video(data)
    if info.get("formats") or info.get("_type"):
        return info
    if data.get("is_video") or data.get("videos") or story:
        raise ValueError("source_unavailable")
    image = (data.get("images") or {}).get("orig")
    if not isinstance(image, dict) or not image.get("url"):
        raise ValueError("source_unavailable")
    return {
        **info,
        **original_image(
            image["url"], str(data.get("title") or "Pinterest"), match[1]
        ),
        "description": data.get("description") or info.get("description"),
        "comment_count": data.get("comment_count"),
        "save_count": data.get("repin_count"),
        "width": image.get("width"),
        "height": image.get("height"),
    }
