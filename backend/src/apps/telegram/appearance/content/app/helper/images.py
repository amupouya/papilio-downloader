"""Parse and format stored Telegram image paths."""

from re import compile

from papilio.types.constants import INT64_MAX

from src.apps.telegram.appearance.content.domain.dtos.types import (
    IMAGE_PATH,
    IMAGE_ROUTE,
)
from src.apps.telegram.appearance.content.domain.models.images import (
    TelegramImageReference,
)

_image_path = compile(IMAGE_PATH)


class ImagePath:
    @staticmethod
    def format(reference: TelegramImageReference) -> str:
        """Return the canonical HTTP path for the stored photo."""
        route = IMAGE_ROUTE.replace("{bot_id:int}", str(reference.bot_id))
        return f"{route}/{reference.file_id}"

    @staticmethod
    def parse(path: str) -> TelegramImageReference | None:
        """Parse a canonical image path within the native numeric ID bounds."""
        match = _image_path.fullmatch(path)
        result = None
        if match:
            bot_id, file_id = int(match[1]), int(match[2])
            if max(bot_id, file_id) <= INT64_MAX:
                result = TelegramImageReference(bot_id, file_id)
        return result
