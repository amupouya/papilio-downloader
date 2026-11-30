from pydantic import BaseModel, NonNegativeInt


class Rendition(BaseModel):
    url: str
    width: NonNegativeInt = 0
    height: NonNegativeInt = 0


class Images(BaseModel):
    candidates: tuple[Rendition, ...] = ()


class Attachment(BaseModel):
    pk: str | None = None
    media_type: int | None = None
    image_versions2: Images | None = None
    video_versions: tuple[Rendition, ...] | None = None


class Author(BaseModel):
    username: str | None = None
    text_post_app_is_private: bool = False


class Caption(BaseModel):
    text: str | None = None


class Post(Attachment):
    code: str
    caption: Caption | None = None
    user: Author | None = None
    carousel_media: tuple[Attachment, ...] | None = None
