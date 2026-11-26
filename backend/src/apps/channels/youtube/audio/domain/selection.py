import re

from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaCollection


def check_video_id(value: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        raise MediaSourceError("invalid_source_identity")


def select_complete_audio(selected: MediaCollection) -> MediaAsset:
    if (
        len(selected.items) != 1
        or selected.items[0].kind is not MediaKind.AUDIO
    ):
        raise MediaSourceError("no_complete_youtube_audio")
    return selected.items[0]
