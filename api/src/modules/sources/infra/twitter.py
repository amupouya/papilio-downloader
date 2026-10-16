"""Bounded source metadata adapter; uses the child HTTP boundary."""

from typing import Any
from urllib.parse import urlencode, urlsplit, urlunsplit

from src.modules.sources.domain.urls import validate_url
from src.modules.sources.infra.images import original_image


def twitter(client: Any, url: str) -> dict[str, Any] | None:
    from yt_dlp.extractor.twitter import TwitterIE

    extractor = TwitterIE(client)
    match = extractor._match_valid_url(url)
    if not match:
        return (
            None  # Spaces and short links stay with their native extractors.
        )
    identity, selected = match.group("id", "index")
    status = extractor._extract_status(identity)
    if not isinstance(status, dict):
        raise ValueError("source_unavailable")
    media = (status.get("extended_entities") or {}).get("media") or []
    if not media:
        return None  # Cards and quoted videos retain native extraction.
    if selected:
        position = int(selected) - 1
        if position < 0 or position >= len(media):
            raise ValueError("source_unavailable")
        media = [media[position]]
    title = str(status.get("full_text") or status.get("text") or "X")[:200]
    entries = []
    for index, item in enumerate(media, 1):
        if item.get("type") == "photo":
            parts = urlsplit(validate_url(item["media_url_https"]))
            image_url = urlunsplit(
                (
                    parts.scheme,
                    parts.netloc,
                    parts.path,
                    urlencode(
                        {
                            "name": "orig",
                            "format": parts.path.rsplit(".", 1)[-1],
                        }
                    ),
                    "",
                )
            )
            entries.append(
                original_image(image_url, title, f"{identity}-{index}")
            )
        else:
            video = item.get("video_info") or {}
            formats = []
            for variant in video.get("variants") or []:
                extracted, _ = extractor._extract_variant_formats(
                    variant, identity
                )
                formats.extend(extracted)
            if not formats:
                raise ValueError("incomplete_catalogue")
            entries.append(
                {
                    "id": str(item.get("id_str") or f"{identity}-{index}"),
                    "title": title,
                    "formats": formats,
                    "thumbnail": item.get("media_url_https"),
                    "duration": float(video.get("duration_millis") or 0) / 1000
                    or None,
                }
            )
    user = status.get("user")
    if not isinstance(user, dict):
        user = {}
    return {
        "id": identity,
        "title": title,
        "entries": entries,
        "description": status.get("full_text") or status.get("text"),
        "uploader": user.get("name"),
        "uploader_id": user.get("screen_name"),
        "like_count": status.get("favorite_count"),
        "comment_count": status.get("reply_count"),
        "repost_count": status.get("retweet_count"),
        "channel_follower_count": user.get("followers_count"),
    }
