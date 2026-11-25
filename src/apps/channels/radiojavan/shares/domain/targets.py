from typing import Literal
from urllib.parse import urlsplit

from src.shared.media.errors import MediaSourceError

TargetKind = Literal["song", "video", "podcast", "playlist", "video_playlist"]
ShareKind = Literal["m", "v", "p"]


def share_target(url: str) -> tuple[TargetKind, str]:
    parts = urlsplit(url).path.strip("/").split("/")
    match parts:
        case ["song", slug] | ["mp3s", "mp3", slug]:
            return "song", slug
        case ["video", slug] | ["videos", "video", slug]:
            return "video", slug
        case ["podcast", slug] | ["podcasts", "podcast", slug]:
            return "podcast", slug
        case ["playlist", "mp3", playlist_id]:
            return "playlist", playlist_id
        case ["playlist", "video", playlist_id]:
            return "video_playlist", playlist_id
    raise MediaSourceError("unsupported_radiojavan_destination")
