from typing import Literal

from pydantic import AliasPath, BaseModel, Field, PositiveInt

from src.shared.infra.spotify.schemas import Artist, Artwork, SpotifyID


class EmbedTrack(BaseModel):
    id: SpotifyID
    type: Literal["track"]
    title: str
    duration: PositiveInt
    album: str | None = Field(
        None, validation_alias=AliasPath("album", "name")
    )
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
