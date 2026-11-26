import re
from typing import Literal
from urllib.parse import urlsplit

from src.shared.media.errors import MediaSourceError


def check_share_code(value: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", value):
        raise MediaSourceError("invalid_source_identity")


def share_target(url: str) -> Literal["set", "track"]:
    parts = urlsplit(url).path.strip("/").split("/")
    if len(parts) == 3 and parts[1] == "sets":
        result = "set"
    elif len(parts) == 2:
        result = "track"
    else:
        raise MediaSourceError("invalid_source_destination")
    return result
