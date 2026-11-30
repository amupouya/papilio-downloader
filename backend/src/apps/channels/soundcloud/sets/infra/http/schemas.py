from typing import Literal

from pydantic import BaseModel, Field, PositiveInt


class PublicSetMember(BaseModel):
    id: PositiveInt
    permalink_url: str | None = None
    access: str | None = None


class PublicSet(BaseModel):
    kind: Literal["playlist"]
    id: PositiveInt | None = None
    title: str = Field(min_length=1)
    permalink_url: str
    track_count: PositiveInt
    tracks: tuple[PublicSetMember, ...] = Field(min_length=1, max_length=100)
