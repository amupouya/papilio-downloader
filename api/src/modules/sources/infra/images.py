"""Bounded source metadata adapter; uses the child HTTP boundary."""

from typing import Any
from urllib.parse import parse_qs, urlsplit

from src.modules.sources.domain.urls import validate_url


def original_image(url: str, title: str, identity: str) -> dict[str, Any]:
    validate_url(url)
    extension = urlsplit(url).path.rsplit(".", 1)[-1].lower()
    extension = parse_qs(urlsplit(url).query).get("format", [extension])[0]
    if extension not in {"jpg", "jpeg", "png", "webp"}:
        raise ValueError("unsupported_source")
    return {
        "id": identity,
        "title": title,
        "url": url,
        "ext": extension,
        "protocol": "https",
        "papilio_image": True,
    }
