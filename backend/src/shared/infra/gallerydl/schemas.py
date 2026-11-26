from pydantic import BaseModel, Field


class GalleryRequest(BaseModel):
    url: str = Field(max_length=8192, repr=False)
    category: str
    subcategories: tuple[str, ...]
    hosts: tuple[str, ...] = Field(min_length=1, max_length=16)
    max_items: int = Field(default=100, ge=1, le=100)
