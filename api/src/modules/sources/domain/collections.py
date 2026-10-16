import re
from urllib.parse import urlsplit


def spotify_collection(url: str) -> bool:
    parts = urlsplit(url)
    return (
        parts.hostname == "open.spotify.com"
        and re.fullmatch(
            r"/(?:intl-[a-z]+/)?(?:playlist|album)/[A-Za-z0-9]{22}", parts.path
        )
        is not None
    )
