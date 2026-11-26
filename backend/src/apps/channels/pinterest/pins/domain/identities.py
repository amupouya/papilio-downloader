import re

from src.shared.media.errors import MediaSourceError


def check_pin_code(value: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", value):
        raise MediaSourceError("invalid_source_identity")
