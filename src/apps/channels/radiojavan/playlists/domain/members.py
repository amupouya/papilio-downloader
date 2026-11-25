from typing import Literal

from src.shared.media.errors import MediaSourceError

RadioJavanPlaylistType = Literal["mp3", "video"]


def require_complete_playlist(
    playlist_id: str | int,
    members: int,
    *,
    total: int | None,
    count: int | None,
    next_page: str | None,
) -> None:
    if (
        not playlist_id
        or not 0 < members <= 100
        or next_page is not None
        or any(
            value != members for value in (total, count) if value is not None
        )
    ):
        raise MediaSourceError("incomplete_radiojavan_playlist")
