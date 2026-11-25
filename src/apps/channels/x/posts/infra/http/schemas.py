from typing import Literal

from pydantic import BaseModel, Field, NonNegativeInt


class PostVariant(BaseModel):
    url: str
    content_type: str
    bitrate: int = 0


class PostVideo(BaseModel):
    variants: tuple[PostVariant, ...]
    duration_millis: NonNegativeInt | None = None


class PostUser(BaseModel):
    name: str | None = None
    screen_name: str | None = None


class PostMedia(BaseModel):
    type: Literal["photo", "video", "animated_gif"]
    media_url_https: str | None = None
    video_info: PostVideo | None = None


class EmbeddedPost(BaseModel):
    id_str: str
    text: str | None = None
    created_at: str | None = None
    user: PostUser | None = None
    favorite_count: NonNegativeInt | None = None
    conversation_count: NonNegativeInt | None = None
    retweet_count: NonNegativeInt | None = None
    lang: str | None = None
    media: tuple[PostMedia, ...] = Field(
        default=(), alias="mediaDetails", max_length=20
    )
