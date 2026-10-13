from dataclasses import dataclass


class PlaylistRejected(ValueError):
    """Stable playlist error, without user content."""


@dataclass(frozen=True)
class PlaylistRecord:
    id: str
    owner_id: int
    title: str
    revision: int = 1
    urls: tuple[str, ...] = ()
    deleted: bool = False
    creation_title: str | None = None


def title_value(value: str) -> str:
    title = " ".join(value.split())
    if not 1 <= len(title) <= 80 or any(ord(c) < 32 for c in title):
        raise PlaylistRejected("invalid_playlist_title")
    return title


def append_urls(
    current: tuple[str, ...], incoming: tuple[str, ...]
) -> tuple[str, ...]:
    result = tuple(dict.fromkeys((*current, *incoming)))
    if len(result) > 50:
        raise PlaylistRejected("playlist_full")
    return result
