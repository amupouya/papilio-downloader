from functools import partial

from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.app.interfaces.uploads import IFileUpload
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.telegram.appearance.content.domain.models.images import (
    TelegramImageReference,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ...domain.dtos.images import TelegramImageInput
from ..interfaces.images import ITelegramImages, ITelegramImageValidation


class TelegramImageUpload:
    def __init__(
        self,
        bots: ITelegramBots,
        files: IFileUpload,
        images: ITelegramImages,
        validate: ITelegramImageValidation,
    ) -> None:
        self.bots = bots
        self.files = files
        self.images = images
        self.validate = validate

    async def upload(
        self,
        bot_id: int,
        source: ByteReceiveStream,
        data: TelegramImageInput,
        *,
        limit: int,
    ) -> TelegramImageReference:
        """Store a validated image and assign its reference to the bot."""
        await self.bots.get(bot_id)
        metadata = FileUpload(
            original_name=data.original_name, mime_type=data.mime_type
        )
        file = await self.files.upload(
            source,
            metadata,
            max_bytes=limit,
            validator=partial(self.validate, data.mime_type),
        )
        reference = await self.images.add(bot_id, file.file.id)
        return reference
