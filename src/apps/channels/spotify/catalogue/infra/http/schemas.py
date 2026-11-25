from typing import Annotated, Literal

from pydantic import (
    AliasChoices,
    AliasPath,
    BaseModel,
    Field,
    NonNegativeInt,
    PositiveInt,
    StringConstraints,
)

SpotifyID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]{22}$")]


class Artist(BaseModel):
    name: str


class Artwork(BaseModel):
    url: str
    width: int | None = Field(
        default=None, validation_alias=AliasChoices("width", "maxWidth")
    )


class EmbedTrack(BaseModel):
    id: SpotifyID
    type: Literal["track"]
    title: str
    duration: PositiveInt
    artists: tuple[Artist, ...] = Field(min_length=1)
    images: tuple[Artwork, ...] = Field(
        default=(), validation_alias=AliasPath("visualIdentity", "image")
    )


class EmbedDocument(BaseModel):
    track: EmbedTrack = Field(
        validation_alias=AliasPath(
            "props", "pageProps", "state", "data", "entity"
        )
    )


class APITrack(BaseModel):
    id: SpotifyID
    type: Literal["track"] = "track"
    name: str
    duration_ms: PositiveInt
    artists: tuple[Artist, ...] = Field(min_length=1)
    images: tuple[Artwork, ...] = Field(
        default=(), validation_alias=AliasPath("album", "images")
    )


class PageEnvelope(BaseModel):
    items: tuple[dict[str, object], ...]
    total: NonNegativeInt
    next: str | None = Field(repr=False)


class AlbumEnvelope(BaseModel):
    id: SpotifyID
    images: tuple[Artwork, ...]
    tracks: PageEnvelope
