import re

from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def check_username(value: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_.]{1,40}", value):
        raise MediaSourceError("invalid_source_identity")


def check_video_id(value: str) -> None:
    if not re.fullmatch(r"[0-9]{1,24}", value):
        raise MediaSourceError("invalid_source_identity")


def check_video_media(result: MediaCollection) -> None:
    if len(result.items) != 1 or result.items[0].kind is not MediaKind.VIDEO:
        raise MediaSourceError("unexpected_tiktok_media")
