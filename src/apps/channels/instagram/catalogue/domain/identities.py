import re

from src.shared.media.errors import MediaSourceError


def check_shortcode(value: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,48}", value):
        raise MediaSourceError("invalid_source_identity")


def check_media_id(value: str) -> None:
    if not re.fullmatch(r"[0-9]{1,24}", value):
        raise MediaSourceError("invalid_source_identity")
