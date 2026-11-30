from papilio.errors.exceptions import ConflictException, ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.db.transaction import active_transaction

from src.apps.telegram.appearance.content.app.interfaces.images import (
    ITelegramImages,
)
from src.apps.telegram.appearance.content.domain.dtos.images import (
    TelegramImageReference,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ...domain.dtos.records import MiniAppAppearanceWrite
from ...domain.models.records import MiniAppAppearanceModel
from ..decorators.records import forget
from ..interfaces.cache import IMiniAppAppearanceCache
from ..interfaces.records import IMiniAppAppearanceRecords


class MiniAppAppearanceService:
    def __init__(
        self,
        bots: ITelegramBots,
        images: ITelegramImages,
        records: IMiniAppAppearanceRecords,
        cache: IMiniAppAppearanceCache,
    ) -> None:
        self.bots = bots
        self.images = images
        self.records = records
        self.cache = cache

    @forget.one
    async def save(
        self, bot_id: int, data: MiniAppAppearanceWrite
    ) -> MiniAppAppearanceModel:
        """Replace a bot's branding and invalidate its cache after commit.

        Args:
            bot_id: Local bot ID.
            data: Complete validated appearance and optional uploaded logo.

        Returns:
            The saved appearance.

        Raises:
            ConflictException: The caller already owns a database transaction.
            NotFoundException: The bot or its selected upload does not exist.
            ValidationException: The logo reference addresses a different bot.
        """
        if active_transaction() is not None:
            raise ConflictException(
                message="Mini App appearance requires a standalone write",
                message_code="mini_app_appearance_requires_own_transaction",
                unique_dict={},
            )
        file_id = None
        if data.logo is not None:
            reference = TelegramImageReference.parse(data.logo)
            if reference is None or reference.bot_id != bot_id:
                raise ValidationException(
                    "Logo must belong to this bot",
                    "mini_app_logo_invalid",
                    ["logo"],
                )
            file_id = reference.file_id
        saved = await self._save(
            MiniAppAppearanceModel(
                id=bot_id,
                template=data.template,
                brand_name=data.brand_name,
                tagline=data.tagline,
                accent=data.accent,
                light_background=data.light_background,
                dark_background=data.dark_background,
                logo_file_id=file_id,
            )
        )
        return saved

    @transactional
    async def _save(
        self, record: MiniAppAppearanceModel
    ) -> MiniAppAppearanceModel:
        await self.bots.get(record.id)
        if record.logo_file_id is not None:
            await self.images.require(record.id, record.logo_file_id)
        saved = await self.records.save(record)
        return saved
