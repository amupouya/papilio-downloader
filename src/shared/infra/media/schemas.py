from pydantic import (
    BaseModel,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveInt,
)


class ExtractedFacts(BaseModel):
    id: str | int | None = None
    description: str | None = None
    uploader: str | None = None
    uploader_id: str | None = None
    channel: str | None = None
    album: str | None = None
    width: NonNegativeInt | None = None
    height: NonNegativeInt | None = None
    upload_date: str | None = None
    release_date: str | None = None
    like_count: NonNegativeInt | None = None
    dislike_count: NonNegativeInt | None = None
    comment_count: NonNegativeInt | None = None
    view_count: NonNegativeInt | None = None
    repost_count: NonNegativeInt | None = None
    share_count: NonNegativeInt | None = None
    save_count: NonNegativeInt | None = None
    download_count: NonNegativeInt | None = None
    language: str | None = None
    license: str | None = None
    availability: str | None = None
    tags: tuple[str, ...] | None = None
    categories: tuple[str, ...] | None = None
    artists: tuple[str, ...] | None = None


class ExtractedMedia(ExtractedFacts):
    url: str = Field(max_length=8192, repr=False)
    extension: str | None = None
    ext: str | None = None
    title: str | None = None
    track: str | None = None
    artist: str | None = None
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
