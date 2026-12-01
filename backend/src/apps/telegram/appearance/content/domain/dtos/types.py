"""Input types for this capability."""

from typing import Annotated, Literal

from pydantic import Field, HttpUrl, UrlConstraints

type BotText = Annotated[str, Field(min_length=1, max_length=4096)]

type BotTextKey = Annotated[
    str, Field(pattern=r"^[a-z][a-z0-9_]*$", max_length=35)
]

IMAGE_ROUTE = "/admin/telegram/bots/{bot_id:int}/content/images"
IMAGE_PATH = (
    r"/admin/telegram/bots/([1-9][0-9]{0,18})"
    r"/content/images/([1-9][0-9]{0,18})"
)

ImageFormat = Literal["image/jpeg", "image/png", "image/webp"]

type StoredImagePath = Annotated[str, Field(pattern=rf"^{IMAGE_PATH}$")]

type HTTPSImage = Annotated[HttpUrl, UrlConstraints(allowed_schemes=["https"])]

type TelegramImage = HTTPSImage | StoredImagePath
