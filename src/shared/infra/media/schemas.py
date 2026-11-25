from pydantic import BaseModel, Field, NonNegativeFloat, PositiveInt


class ExtractedMedia(BaseModel):
    url: str = Field(max_length=8192, repr=False)
    extension: str | None = None
    ext: str | None = None
    title: str | None = None
    description: str | None = None
    track: str | None = None
    artist: str | None = None
    uploader: str | None = None
    thumbnail: str | None = Field(default=None, repr=False)
    filesize: PositiveInt | None = None
    duration: NonNegativeFloat | None = None
    protocol: str | None = None
    format_id: str | None = None
    vcodec: str | None = None
    acodec: str | None = None
    is_live: bool | None = None
    live_status: str | None = None
    has_drm: bool | str | None = None
    http_headers: dict[str, str] = Field(default_factory=dict, repr=False)


class ExtractedCollection(BaseModel):
    items: tuple[ExtractedMedia, ...] = Field(min_length=1, max_length=100)
