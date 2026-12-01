"""Input for uploading a Telegram content photo."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import ContentType
from pydantic import Field

from .types import ImageFormat

MAX_PHOTO_BYTES = 10_000_000


class TelegramImageInput(BaseDTO):
    original_name: Annotated[ContentType, Field(min_length=1)]
    mime_type: ImageFormat
