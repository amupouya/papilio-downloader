from pydantic import AliasPath, BaseModel, Field


class Pin(BaseModel):
    id: str | None = None
    type: str | None = None
    title: str | None = None
    description: str | None = None
    thumbnail: str | None = Field(
        default=None, validation_alias=AliasPath("images", "orig", "url")
    )


class PinterestPage(BaseModel):
    results: tuple[Pin, ...] = Field(
        validation_alias=AliasPath("resource_response", "data", "results")
    )
    bookmarks: tuple[str, ...] = Field(
        default=(),
        validation_alias=AliasPath("resource", "options", "bookmarks"),
        repr=False,
    )
