import re

from src.shared.media.errors import MediaSourceError


def check_status_id(value: str) -> None:
    if not re.fullmatch(r"[0-9]{1,24}", value):
        raise MediaSourceError("invalid_source_identity")
