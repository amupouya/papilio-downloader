from pydantic import (
    AliasChoices,
    AliasPath,
    BaseModel,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    OnErrorOmit,
    PositiveInt,
)


class ResolverAuthor(BaseModel):
    nickname: str | None = None
    unique_id: str | None = None


class ResolverVideo(BaseModel):
    id: str = Field(
        validation_alias=AliasChoices("id", "aweme_id"),
        pattern=r"^[0-9]{8,24}$",
    )
    play: str = Field(repr=False)
    title: str | None = None
    duration: NonNegativeFloat | None = None
    size: NonNegativeInt | None = None
    author: ResolverAuthor | None = None
    cover: str | None = Field(default=None, repr=False)
    create_time: PositiveInt | None = None
    play_count: NonNegativeInt | None = None
    digg_count: NonNegativeInt | None = None
    comment_count: NonNegativeInt | None = None
    share_count: NonNegativeInt | None = None
    download_count: NonNegativeInt | None = None
    images: tuple[str, ...] | None = None


class ResolverReply(BaseModel):
    code: int
    data: ResolverVideo | None = None


class PlaybackRenditionAddress(BaseModel):
    urls: tuple[str, ...] = Field(alias="UrlList", repr=False)
    width: PositiveInt = Field(alias="Width")
    height: PositiveInt = Field(alias="Height")
    size: NonNegativeInt | None = Field(default=None, alias="DataSize")


class PlaybackRendition(BaseModel):
    address: PlaybackRenditionAddress = Field(alias="PlayAddr")
    bitrate: NonNegativeInt = Field(default=0, alias="Bitrate")
    codec: str = Field(default="", alias="CodecType")


class PlaybackVideo(BaseModel):
    url: str = Field(alias="playAddr", repr=False)
    size: NonNegativeInt | None = None
    duration: NonNegativeFloat | None = None
    width: NonNegativeInt | None = None
    height: NonNegativeInt | None = None
    cover: str | None = Field(default=None, repr=False)
    variants: tuple[OnErrorOmit[PlaybackRendition], ...] | None = Field(
        default=(), alias="bitrateInfo"
    )


class PlaybackAuthor(BaseModel):
    nickname: str | None = None
    unique_id: str | None = Field(default=None, alias="uniqueId")


class PlaybackStats(BaseModel):
    views: NonNegativeInt | None = Field(default=None, alias="playCount")
    likes: NonNegativeInt | None = Field(default=None, alias="diggCount")
    comments: NonNegativeInt | None = Field(default=None, alias="commentCount")
    shares: NonNegativeInt | None = Field(default=None, alias="shareCount")


class PlaybackMusic(BaseModel):
    play_url: str | None = Field(default=None, alias="playUrl", repr=False)


class PlaybackPost(BaseModel):
    id: str
    video: PlaybackVideo | None = None
    music: PlaybackMusic | None = None
    description: str | None = Field(default=None, alias="desc")
    author: PlaybackAuthor = Field(default_factory=PlaybackAuthor)
    stats: PlaybackStats = Field(default_factory=PlaybackStats)
    published_at: NonNegativeInt | None = Field(
        default=None, alias="createTime"
    )
    images: object | None = Field(default=None, alias="imagePost", repr=False)


class PlaybackPage(BaseModel):
    status: int = Field(
        validation_alias=AliasPath(
            "__DEFAULT_SCOPE__", "webapp.video-detail", "statusCode"
        )
    )
    post: PlaybackPost | None = Field(
        default=None,
        validation_alias=AliasPath(
            "__DEFAULT_SCOPE__",
            "webapp.video-detail",
            "itemInfo",
            "itemStruct",
        ),
    )
