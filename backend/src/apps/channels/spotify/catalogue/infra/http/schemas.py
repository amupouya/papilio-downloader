from typing import Literal

from pydantic import AliasPath, BaseModel, Field, NonNegativeInt, PositiveInt

from src.shared.infra.spotify.schemas import Artist, Artwork, SpotifyID


class APITrack(BaseModel):
    id: SpotifyID
    type: Literal["track"] = "track"
    name: str
    duration_ms: PositiveInt
    album: str | None = Field(
        None, validation_alias=AliasPath("album", "name")
    )
    disc_number: PositiveInt | None = None
    track_number: PositiveInt | None = None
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
