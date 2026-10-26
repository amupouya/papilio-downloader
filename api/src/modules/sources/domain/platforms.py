"""Source identity shared by admission and extraction adapters."""

from urllib.parse import urlsplit

PLATFORMS = {
    "youtube": ("youtube.com", "youtu.be", "youtube-nocookie.com"),
    "instagram": ("instagram.com",),
    "soundcloud": ("soundcloud.com",),
    "spotify": ("spotify.com", "spotify.link"),
    "twitter": ("twitter.com", "x.com", "t.co"),
    "pinterest": ("pinterest.com", "pin.it"),
    "tiktok": ("tiktok.com", "tiktokv.com"),
    "radiojavan": ("radiojavan.com", "rj.app"),
}


def source_platform(url: str) -> str | None:
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    for platform, domains in PLATFORMS.items():
        if any(
            host == domain or host.endswith("." + domain) for domain in domains
        ):
            return platform
    return None
