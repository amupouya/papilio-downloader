import re

from src.shared.media.errors import MediaSourceError


def check_post_code(code: str) -> None:
    """Require a Threads shortcode before building a provider URL."""
    if re.fullmatch(r"[A-Za-z0-9_-]{1,32}", code) is None:
        raise MediaSourceError("invalid_threads_post")
