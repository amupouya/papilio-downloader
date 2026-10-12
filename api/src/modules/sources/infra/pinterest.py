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
    match = re.fullmatch(r"/pin/(?:[^/]*--)?(\d+)/?", urlsplit(canonical).path)
    if not match:
        raise ValueError("unsupported_source")
    extractor = PinterestIE(client)
    data = extractor._call_api(
        "Pin",
        match[1],
        {"field_set_key": "unauth_react_main_pin", "id": match[1]},
    )["data"]
    info = extractor._extract_video(data)
    if info.get("formats") or info.get("_type"):
        return info
    image = (data.get("images") or {}).get("orig")
    if not isinstance(image, dict) or not image.get("url"):
        raise ValueError("source_unavailable")
    return original_image(
        image["url"], str(data.get("title") or "Pinterest"), match[1]
    )
