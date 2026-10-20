from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

PlaylistURL = Annotated[str, Field(min_length=8, max_length=2048)]


class PlaylistMemberView(BaseModel):
    url: PlaylistURL
    item_id: UUID
    filename: str = Field(max_length=120)
    title: str | None = Field(default=None, max_length=1000)


class PlaylistView(BaseModel):
    id: UUID
    title: str = Field(min_length=1, max_length=80)
    revision: int = Field(ge=1)
    urls: list[PlaylistURL] = Field(default_factory=list, max_length=50)
    members: list[PlaylistMemberView] = Field(
        default_factory=list, max_length=50
    )


class PlaylistCreate(BaseModel):
    request_key: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=80)


class PlaylistRevision(BaseModel):
    revision: int = Field(ge=1)


class PlaylistAdd(PlaylistRevision):
    urls: list[PlaylistURL] = Field(min_length=1, max_length=50)


class PlaylistRename(PlaylistRevision):
    title: str = Field(min_length=1, max_length=80)


class PlaylistMove(PlaylistRevision):
    position: int = Field(ge=0, le=49)
    target: int = Field(ge=0, le=49)


class PlaylistDownload(PlaylistRevision):
    request_key: str = Field(min_length=1, max_length=100)
    status_message_id: int | None = Field(default=None, gt=0)


class PlaylistRetry(BaseModel):
    request_key: str = Field(min_length=1, max_length=100)
    status_message_id: int | None = Field(default=None, gt=0)


class PlaylistShareUpdate(BaseModel):
    allow_add: bool = False


class PlaylistShareView(BaseModel):
    token: str = Field(min_length=32, max_length=32)
    allow_add: bool


class SharedPlaylistView(BaseModel):
    playlist: PlaylistView
    can_add: bool
