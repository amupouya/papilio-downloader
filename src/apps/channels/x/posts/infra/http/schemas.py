from typing import Literal

from pydantic import BaseModel, Field


class PostVariant(BaseModel):
    url: str
    content_type: str
    bitrate: int = 0


class PostVideo(BaseModel):
    variants: tuple[PostVariant, ...]


class PostMedia(BaseModel):
    type: Literal["photo", "video", "animated_gif"]
    media_url_https: str | None = None
    video_info: PostVideo | None = None


class EmbeddedPost(BaseModel):
    id_str: str
    media: tuple[PostMedia, ...] = Field(
        default=(), alias="mediaDetails", max_length=20
    )
