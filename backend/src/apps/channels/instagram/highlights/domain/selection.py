import re

from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def check_highlight_identity(highlight_id: str, media_id: str | None) -> None:
    if not re.fullmatch(r"[0-9]{1,24}", highlight_id) or (
        media_id is not None and not re.fullmatch(r"[0-9]{1,24}", media_id)
    ):
        raise MediaSourceError("invalid_source_identity")


def check_selected_media(media: MediaCollection, media_id: str | None) -> None:
    if media_id is not None and len(media.items) != 1:
        raise MediaSourceError("unexpected_highlight_media")
