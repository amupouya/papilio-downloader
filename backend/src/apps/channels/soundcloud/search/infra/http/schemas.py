from pydantic import AliasPath, BaseModel, Field, NonNegativeInt, PositiveInt


class Track(BaseModel):
    id: PositiveInt
    title: str
    permalink_url: str
    duration: NonNegativeInt | None = None
    full_duration: NonNegativeInt | None = None
    artist: str | None = Field(
        default=None,
        validation_alias=AliasPath("publisher_metadata", "artist"),
    )
    uploader: str | None = Field(
        default=None, validation_alias=AliasPath("user", "username")
    )
    artwork_url: str | None = None
    avatar_url: str | None = Field(
        default=None, validation_alias=AliasPath("user", "avatar_url")
    )
    access: str | None = None


class SoundCloudPage(BaseModel):
    collection: tuple[Track, ...]
    next_href: str | None = Field(default=None, repr=False)
