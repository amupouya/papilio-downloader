import re

from src.shared.media.errors import MediaSourceError


def check_spotify_id(media_id: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9]{22}", media_id):
        raise MediaSourceError("invalid_spotify_identity")
