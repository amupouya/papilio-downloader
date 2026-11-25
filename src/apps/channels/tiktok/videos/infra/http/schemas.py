from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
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
