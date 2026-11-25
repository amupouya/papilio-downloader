from typing import Annotated

from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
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
