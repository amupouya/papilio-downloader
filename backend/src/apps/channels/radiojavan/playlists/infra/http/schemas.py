from pydantic import AliasChoices, BaseModel, Field, NonNegativeInt

from src.shared.infra.radiojavan.schemas import RadioMedia


class RadioPlaylist(BaseModel):
    id: str | int
    items: tuple[RadioMedia, ...]
    total: NonNegativeInt | None = None
    count: NonNegativeInt | None = None
    next: str | None = Field(None, repr=False)


class PublicPlaylist(BaseModel):
    id: str | int | None = None
    items: tuple[RadioMedia, ...] = Field(
        validation_alias=AliasChoices("mp3s", "videos", "items")
    )
    total: NonNegativeInt = Field(
        validation_alias=AliasChoices(
            "total_count", "total", "items_count", "count"
        )
    )
    count: NonNegativeInt | None = None
    next: str | None = Field(None, repr=False)
