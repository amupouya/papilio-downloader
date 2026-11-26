import re

from src.shared.media.errors import MediaSourceError

_IDENTITY = re.compile(r"[A-Za-z0-9_.+~-]{1,180}")


def check_identity(value: str) -> None:
    if value in {".", ".."} or not _IDENTITY.fullmatch(value):
        raise MediaSourceError("invalid_source_identity")
