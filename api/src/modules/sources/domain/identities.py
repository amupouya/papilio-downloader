"""Canonical public identities; keep content-changing URL options."""

import re
from urllib.parse import parse_qs, urlsplit


def canonical_download_url(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    query = parse_qs(parts.query, keep_blank_values=True)
    tracking = {
        "si",
        "feature",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "ab_channel",
        "pp",
    }
    video = None
    if host in {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
    }:
        if parts.path == "/watch" and len(query.get("v", [])) == 1:
            video = query["v"][0]
            tracking.add("v")
        elif parts.path.startswith("/shorts/"):
            video = parts.path.removeprefix("/shorts/").rstrip("/")
    elif host == "youtu.be":
        video = parts.path.strip("/")
    if (
        video
        and re.fullmatch(r"[A-Za-z0-9_-]{11}", video)
        and set(query) <= tracking
    ):
        return "https://www.youtube.com/watch?v=" + video
    return url
