from papilio.errors.exceptions import NotFoundException, ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks

from src.apps.telegram.appearance.content.app.helper.images import ImagePath
from src.apps.telegram.appearance.content.domain.models.db import (
    TelegramImageModel,
)
from src.apps.telegram.appearance.content.domain.models.images import (
    TelegramImageReference,
)

from ..interfaces.images import ITelegramImageRecords


class TelegramImages(Checks[TelegramImageModel]):
    entity = "TelegramImage"

    def __init__(self, records: ITelegramImageRecords) -> None:
        self.records = records

    @transactional
    async def add(self, bot_id: int, file_id: int) -> TelegramImageReference:
        """Register an already stored logical file under exactly one bot."""
        record = await self.records.create(
            TelegramImageModel(bot_id=bot_id, file_id=file_id)
        )
        return TelegramImageReference(record.bot_id, record.file_id)

    async def require(self, bot_id: int, file_id: int) -> None:
        """Require the logical file to be an upload under the requested bot."""
        record = await self.records.find(bot_id, file_id)
        self._check_for_existence("file_id", file_id, record)

    async def check_paths(self, bot_id: int, paths: list[str]) -> None:
        """Require that every internal image belongs to this bot."""
        ids: set[int] = set()
        for path in paths:
            if path.startswith("/"):
                reference = ImagePath.parse(path)
                if reference is None or reference.bot_id != bot_id:
                    raise ValidationException(
                        "Image must belong to this bot",
                        "telegram_image_invalid",
                        ["images"],
                    )
                ids.add(reference.file_id)
        if ids:
            missing = ids - await self.records.owned_ids(bot_id, ids)
            if missing:
                raise NotFoundException(
                    "Bot image not found",
                    "telegram_image_missing",
                    self.entity,
                    "file_id",
                    min(missing),
                )
