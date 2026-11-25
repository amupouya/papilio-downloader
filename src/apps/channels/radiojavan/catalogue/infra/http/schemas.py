from pydantic import BaseModel, Field, NonNegativeFloat, NonNegativeInt


class RadioMedia(BaseModel):
    id: str | int
    type: str | None = None
    song: str | None = None
    title: str | None = None
    artist: str | None = None
    podcast_artist: str | None = None
    duration: NonNegativeFloat | None = None
    premium_only: bool = False
    hq_link: str | None = Field(None, repr=False)
    link: str | None = Field(None, repr=False)
    lq_link: str | None = Field(None, repr=False)
    hq_hls: str | None = Field(None, repr=False)
    hls_link: str | None = Field(None, repr=False)
    hls: str | None = Field(None, repr=False)
    photo: str | None = Field(None, repr=False)
    photo_large: str | None = Field(None, repr=False)


class RadioPlaylist(BaseModel):
    id: str | int
    items: tuple[RadioMedia, ...]
    total: NonNegativeInt | None = None
    count: NonNegativeInt | None = None
    next: str | None = Field(None, repr=False)
