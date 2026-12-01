from io import BytesIO

from anyio import EndOfStream, to_thread
from anyio.abc import ByteReceiveStream
from papilio.errors.exceptions import ValidationException
from PIL import Image

from src.apps.telegram.appearance.content.domain.dtos.types import ImageFormat


class TelegramPhotoValidation:
    formats = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}

    async def __call__(
        self, mime: ImageFormat, source: ByteReceiveStream
    ) -> None:
        """Decode a bounded static photo before storage publishes it."""
        body = BytesIO()
        try:
            while True:
                body.write(await source.receive())
        except EndOfStream:
            pass
        body.seek(0)
        valid = await to_thread.run_sync(
            self.is_valid, body, self.formats[mime]
        )
        if not valid:
            raise ValidationException(
                "Upload a valid static photo with compatible dimensions",
                "telegram_image_invalid",
                ["image"],
            )

    @staticmethod
    def is_valid(body: BytesIO, format: str) -> bool:
        """Check the declared format, dimensions, and compressed image."""
        try:
            with Image.open(body, formats=[format]) as image:
                width, height = image.size
                valid = (
                    min(width, height) > 0
                    and width + height <= 10_000
                    and max(width, height) <= 20 * min(width, height)
                    and getattr(image, "n_frames", 1) == 1
                )
                if valid:
                    image.load()
        except (
            OSError,
            ValueError,
            SyntaxError,
            Image.DecompressionBombError,
        ):
            valid = False
        return valid
