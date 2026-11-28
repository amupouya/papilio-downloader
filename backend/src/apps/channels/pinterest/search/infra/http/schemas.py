from pydantic import AliasPath, BaseModel, Field


class StoryPin(BaseModel):
    page_count: int | None = None
    static_page_count: int | None = None


class Pin(BaseModel):
    id: str | None = None
    type: str | None = None
    title: str | None = None
    description: str | None = None
    grid_title: str | None = None
    seo_alt_text: str | None = None
    videos: dict[str, object] | None = None
    carousel_data: dict[str, object] | None = None
    story_pin_data: StoryPin | None = None
    story_pin_data_id: str | None = None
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
