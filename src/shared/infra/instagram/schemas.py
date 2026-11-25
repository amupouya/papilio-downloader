from pydantic import BaseModel, Field


class EmbedItem(BaseModel):
    is_video: bool
    display_url: str | None = None
    video_url: str | None = None


class EmbedEdge(BaseModel):
    node: EmbedItem


class EmbedSidecar(BaseModel):
    edges: tuple[EmbedEdge, ...] = Field(min_length=1, max_length=100)


class EmbedPost(EmbedItem):
    shortcode: str
    typename: str = Field(alias="__typename")
    edge_sidecar_to_children: EmbedSidecar | None = None


class EmbedData(BaseModel):
    shortcode_media: EmbedPost


class EmbedContext(BaseModel):
    gql_data: EmbedData
