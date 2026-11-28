from pydantic import BaseModel


class PlaylistEntry(BaseModel):
    video_id: str | None
    url: str | None = None


class PlaylistItems(BaseModel):
    items: tuple[PlaylistEntry, ...]
    has_more: bool
