import re

from src.shared.media.errors import MediaSourceError


def check_space_id(value: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9]{13}", value):
        raise MediaSourceError("invalid_source_identity")
