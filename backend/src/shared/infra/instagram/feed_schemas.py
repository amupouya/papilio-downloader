from typing import Literal

from pydantic import (
    AliasPath,
    BaseModel,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
)


class ReelOwner(BaseModel):
    username: str
    is_private: bool


class ReelCandidate(BaseModel):
    url: str
    width: NonNegativeInt = 0
    height: NonNegativeInt = 0


class ReelMember(BaseModel):
    pk: str | int
    media_type: Literal[1, 2]
    photos: tuple[ReelCandidate, ...] = Field(
        default=(), validation_alias=AliasPath("image_versions2", "candidates")
    )
    video_versions: tuple[ReelCandidate, ...] | None = None
    video_duration: NonNegativeFloat | None = None
    taken_at: NonNegativeInt | None = None
    caption: str | None = Field(
        default=None, validation_alias=AliasPath("caption", "text")
    )
    like_count: NonNegativeInt | None = None
    view_count: NonNegativeInt | None = None


class PublicReel(BaseModel):
    user: ReelOwner
    items: tuple[ReelMember, ...] = Field(min_length=1, max_length=100)
    media_count: NonNegativeInt | None = None


class ReelFeed(BaseModel):
    reels: dict[str, PublicReel] = Field(default_factory=dict)
