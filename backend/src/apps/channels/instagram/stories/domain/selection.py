import re

from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def check_story_identity(username: str, media_id: str | None) -> None:
    if username.lower() in {"highlights", "me"} or not re.fullmatch(
        r"[A-Za-z0-9_.]{1,30}", username
    ):
        raise MediaSourceError("invalid_source_identity")
    if media_id is not None and not re.fullmatch(r"[0-9]{1,24}", media_id):
        raise MediaSourceError("invalid_source_identity")


def check_selected_media(media: MediaCollection, media_id: str | None) -> None:
    if media_id is not None and len(media.items) != 1:
        raise MediaSourceError("unexpected_story_media")
