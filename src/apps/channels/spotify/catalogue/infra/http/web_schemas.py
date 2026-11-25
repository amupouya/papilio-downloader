from pydantic import (
    AliasChoices,
    AliasPath,
    BaseModel,
    Field,
    NonNegativeInt,
    PositiveInt,
)

from src.shared.infra.spotify.schemas import Artist, Artwork


class WebArtist(BaseModel):
    profile: Artist


class WebTrack(BaseModel):
    uri: str
    name: str
    duration_ms: PositiveInt = Field(
        validation_alias=AliasPath("duration", "totalMilliseconds")
    )
    artists: tuple[WebArtist, ...] = Field(
        min_length=1, validation_alias=AliasPath("artists", "items")
    )
    images: tuple[Artwork, ...] = Field(
        default=(),
        validation_alias=AliasPath("albumOfTrack", "coverArt", "sources"),
    )


class WebMember(BaseModel):
    track: WebTrack = Field(
        validation_alias=AliasChoices("track", AliasPath("itemV2", "data"))
    )


class WebPage(BaseModel):
    items: tuple[WebMember, ...]
    total: NonNegativeInt = Field(alias="totalCount")


class WebCollection(BaseModel):
    uri: str
    page: WebPage = Field(validation_alias=AliasChoices("tracksV2", "content"))
    images: tuple[Artwork, ...] = Field(
        default=(),
        validation_alias=AliasChoices(
            AliasPath("coverArt", "sources"),
            AliasPath("images", "items", 0, "sources"),
        ),
    )


class WebState(BaseModel):
    entities: dict[str, object] = Field(
        validation_alias=AliasPath("entities", "items")
    )
