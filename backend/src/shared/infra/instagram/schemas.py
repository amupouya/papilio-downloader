from pydantic import (
    AliasPath,
    BaseModel,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
)


class EmbedDimensions(BaseModel):
    width: NonNegativeInt
    height: NonNegativeInt


class EmbedItem(BaseModel):
    id: str | None = None
    is_video: bool
    display_url: str | None = None
    video_url: str | None = None
    video_duration: NonNegativeFloat | None = None
    dimensions: EmbedDimensions | None = None


class EmbedEdge(BaseModel):
    node: EmbedItem


class EmbedSidecar(BaseModel):
    edges: tuple[EmbedEdge, ...] = Field(min_length=1, max_length=100)


class EmbedPost(EmbedItem):
    shortcode: str
    typename: str = Field(alias="__typename")
    edge_sidecar_to_children: EmbedSidecar | None = None
    author: str | None = Field(
        None, validation_alias=AliasPath("owner", "username")
    )
    caption: str | None = Field(
        None,
        validation_alias=AliasPath(
            "edge_media_to_caption", "edges", 0, "node", "text"
        ),
    )
    likes: NonNegativeInt | None = Field(
        None, validation_alias=AliasPath("edge_liked_by", "count")
    )
    comments: NonNegativeInt | None = Field(
        None, validation_alias=AliasPath("edge_media_to_comment", "count")
    )
    video_view_count: NonNegativeInt | None = None


class EmbedData(BaseModel):
    shortcode_media: EmbedPost


class EmbedContext(BaseModel):
    gql_data: EmbedData
