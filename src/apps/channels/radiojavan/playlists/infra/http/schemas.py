from pydantic import BaseModel, Field, NonNegativeInt

from src.shared.infra.radiojavan.schemas import RadioMedia


class RadioPlaylist(BaseModel):
    id: str | int
    items: tuple[RadioMedia, ...]
    total: NonNegativeInt | None = None
    count: NonNegativeInt | None = None
    next: str | None = Field(None, repr=False)
