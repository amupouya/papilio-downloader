"""Canonical public identities; preserve content options and opaque URLs."""

import re
from urllib.parse import parse_qs, unquote, urlsplit, urlunsplit

_YOUTUBE = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}
_TRACKING = {
    "si",
    "feature",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "ab_channel",
    "pp",
}
_OPTIONS = {"v", "list", "index", "t", "start", "end", "app", "lc", "playnext"}


def canonical_download_url(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().rstrip(".")
    try:
        opaque = (
            parts.scheme not in {"http", "https"}
            or parts.username is not None
            or parts.password is not None
            or parts.port not in (None, 80 if parts.scheme == "http" else 443)
            or bool(parts.fragment)
        )
    except ValueError:
        return url
    query = parse_qs(parts.query, keep_blank_values=True)
    if opaque or set(query) - (_TRACKING | _OPTIONS):
        return url
    video = None
    path = unquote(parts.path)
    if host in _YOUTUBE:
        if path == "/watch" and len(query.get("v", [])) == 1:
            video = query["v"][0]
        elif "v" not in query:
            match = re.fullmatch(
                r"/(?:shorts|embed|live|v)/([A-Za-z0-9_-]{11})/?", path
            )
            video = match[1] if match else None
    elif host in {"youtu.be", "www.youtu.be"} and "v" not in query:
        video = path.strip("/")
    else:
        return url
    if video and re.fullmatch(r"[A-Za-z0-9_-]{11}", video):
        if set(query) <= (_TRACKING | {"v"}):
            return "https://www.youtube.com/watch?v=" + video
        # Keep query values/order/duplicates intact, including list and time.
        suffix = parts.query
        if path != "/watch":
            suffix = "v=" + video + ("&" + suffix if suffix else "")
        return urlunsplit(("https", "www.youtube.com", "/watch", suffix, ""))
    if host in _YOUTUBE and host != "www.youtube.com":
        return urlunsplit(
            ("https", "www.youtube.com", parts.path, parts.query, "")
        )
    return url
