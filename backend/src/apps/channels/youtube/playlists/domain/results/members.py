from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlaylistMember:
    video_id: str | None
    is_short: bool = False


@dataclass(frozen=True, slots=True)
class PlaylistMembers:
    items: tuple[PlaylistMember, ...]
    has_more: bool = False
