"""Keep signed and authenticated inputs private."""

from urllib.parse import parse_qsl, urlsplit

from src.modules.sources.domain.platforms import source_platform


def public_candidate(url: str, authenticated_youtube: bool = False) -> bool:
    platform = source_platform(url)
    if platform not in {
        "youtube",
        "spotify",
        "soundcloud",
        "tiktok",
        "instagram",
        "twitter",
        "pinterest",
        "radiojavan",
    }:
        return False
    if authenticated_youtube and platform in {"youtube", "spotify"}:
        return False
    allowed = {
        "v",
        "list",
        "index",
        "t",
        "si",
        "feature",
        "igsh",
        "igshid",
        "s",
        "is_from_webapp",
        "sender_device",
        "web_id",
        "utm_source",
        "utm_medium",
        "utm_campaign",
    }
    return all(
        key.lower() in allowed
        for key, _ in parse_qsl(urlsplit(url).query, keep_blank_values=True)
    )
