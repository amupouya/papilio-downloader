"""Select public facts without retaining credentials or media URLs."""

import math
from typing import Any

from downloader_contracts.media import MediaMetadata

TEXT_FACTS = {
    "id": "source_id",
    "uploader_id": "author_id",
    "channel_id": "channel_id",
    "album": "album",
    "track": "track",
    "artist": "artist",
    "license": "license",
    "language": "language",
    "location": "location",
    "channel": "channel",
    "availability": "availability",
    "release_date": "release_date",
    "series": "series",
    "season": "season",
}
COUNT_FACTS = {
    "share_count": "shares",
    "save_count": "saves",
    "download_count": "downloads",
    "dislike_count": "dislikes",
    "track_number": "track_number",
    "disc_number": "disc_number",
    "channel_follower_count": "followers",
    "age_limit": "age_limit",
}


def public_metadata(
    provider: str, entry: dict[str, Any], parent: dict[str, Any] | None = None
) -> dict:
    data = {
        **(parent or {}),
        **{k: v for k, v in entry.items() if v is not None and v != ""},
    }

    def text(key: str, limit: int):
        value = data.get(key)
        return value[:limit] if isinstance(value, str) and value else None

    def number(key: str, integer: bool = True):
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if not math.isfinite(value) or value < 0 or value > 2**63 - 1:
            return None
        return int(value) if integer else float(value)

    facts: dict[str, Any] = {
        label: value
        for key, label in TEXT_FACTS.items()
        if (value := text(key, 1000)) is not None
    }
    facts.update(
        {
            label: value
            for key, label in COUNT_FACTS.items()
            if (value := number(key)) is not None
        }
    )
    for key in ("tags", "categories", "artists"):
        values = data.get(key)
        if isinstance(values, list):
            selected = [v for v in values[:100] if isinstance(v, str)]
            if selected:
                facts[key] = ", ".join(selected)[:2000]
    return MediaMetadata.model_validate(
        dict(
            provider=provider or "direct",
            title=text("title", 1000),
            description=text("description", 30000),
            author=text("uploader", 300)
            or text("channel", 300)
            or text("creator", 300)
            or (text("artist", 300) if provider == "spotify" else None),
            published_at=text("upload_date", 64) or text("release_date", 64),
            duration=number("duration", False),
            width=number("width"),
            height=number("height"),
            likes=number("like_count"),
            comments=number("comment_count"),
            views=number("view_count"),
            reposts=number("repost_count"),
            facts=facts,
        )
    ).model_dump(mode="json")
