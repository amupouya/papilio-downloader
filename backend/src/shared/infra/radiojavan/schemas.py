from typing import Annotated

from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
)

type PublicCount = NonNegativeInt | Annotated[str, Field(max_length=32)]


class RadioAlbum(BaseModel):
    title: str | None = Field(
        None, validation_alias=AliasChoices("title", "name", "album")
    )


class RadioMedia(BaseModel):
    id: str | int
    type: str | None = None
    song: str | None = None
    title: str | None = None
    artist: str | None = None
    podcast_artist: str | None = None
    duration: NonNegativeFloat | None = None
    description: str | None = None
    album: str | RadioAlbum | None = None
    created_at: str | None = None
    plays: PublicCount | None = None
    views: PublicCount | None = None
    likes: PublicCount | None = None
    dislikes: PublicCount | None = None
    downloads: PublicCount | None = None
    premium_only: bool = False
    hq_link: str | None = Field(None, repr=False)
    link: str | None = Field(None, repr=False)
    lq_link: str | None = Field(None, repr=False)
    hq_hls: str | None = Field(None, repr=False)
    hls_link: str | None = Field(None, repr=False)
    hls: str | None = Field(None, repr=False)
    photo: str | None = Field(None, repr=False)
    photo_large: str | None = Field(None, repr=False)
