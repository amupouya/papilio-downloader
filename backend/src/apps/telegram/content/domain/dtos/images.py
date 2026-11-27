from dataclasses import dataclass
from re import compile
from typing import Annotated, Literal, Self

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import ContentType
from papilio.types.constants import INT64_MAX
from pydantic import Field, HttpUrl, UrlConstraints

ImageFormat = Literal["image/jpeg", "image/png", "image/webp"]
IMAGE_ROUTE = "/admin/telegram/bots/{bot_id:int}/content/images"
IMAGE_PATH = (
    r"/admin/telegram/bots/([1-9][0-9]{0,18})"
    r"/content/images/([1-9][0-9]{0,18})"
)
MAX_PHOTO_BYTES = 10_000_000
type StoredImagePath = Annotated[str, Field(pattern=rf"^{IMAGE_PATH}$")]
type HTTPSImage = Annotated[HttpUrl, UrlConstraints(allowed_schemes=["https"])]
type TelegramImage = HTTPSImage | StoredImagePath


class TelegramImageInput(BaseDTO):
    original_name: Annotated[ContentType, Field(min_length=1)]
    mime_type: ImageFormat


@dataclass(frozen=True, slots=True)
class TelegramImageReference:
    bot_id: int
    file_id: int

    @property
    def path(self) -> str:
        return (
            IMAGE_ROUTE.replace("{bot_id:int}", str(self.bot_id))
            + f"/{self.file_id}"
        )

    @classmethod
    def parse(cls, path: str) -> Self | None:
        """Parse a canonical image path within the native numeric ID bounds."""
        match = _image_path.fullmatch(path)
        result = None
        if match:
            bot_id, file_id = int(match[1]), int(match[2])
            if max(bot_id, file_id) <= INT64_MAX:
                result = cls(bot_id, file_id)
        return result


_image_path = compile(IMAGE_PATH)
