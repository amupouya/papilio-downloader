from papilio.core.config import Settings
from papilio.errors.exceptions import ConflictException
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.db.transaction import active_transaction
from papilio.security.crypto import decrypt, encrypt
from papilio.tools.checks import Checks
from pydantic import SecretStr

from src.apps.telegram.connections.bot_api.app.interfaces.cache import (
    IBotAPISettingsCache,
)
from src.apps.telegram.connections.bot_api.app.interfaces.credentials import (
    IBotAPISettingsRecords,
)
from src.apps.telegram.connections.bot_api.domain.dtos.credentials import (
    BotAPIWrite,
)
from src.apps.telegram.connections.bot_api.domain.models.credentials import (
    BotAPISettingsModel,
)
from src.apps.telegram.connections.bot_api.domain.results.credentials import (
    BotAPICredentials,
)


class BotAPISettings(Checks[BotAPISettingsModel]):
    entity = "BotAPISettings"

    def __init__(
        self,
        records: IBotAPISettingsRecords,
        settings: Settings,
        cache: IBotAPISettingsCache,
    ) -> None:
        self.records = records
        self.settings = settings
        self.cache = cache

    async def save(self, data: BotAPIWrite) -> int:
        """Replace the deployment's application ID and encrypted hash."""
        if active_transaction() is not None:
            raise ConflictException(
                message="Bot API settings require a standalone write",
                message_code="telegram_bot_api_requires_own_transaction",
                unique_dict={},
            )
        ciphertext = encrypt(data.api_hash.get_secret_value(), self._key())
        api_id = await self._save(data.api_id, ciphertext)
        await self.cache.forget()
        return api_id

    @transactional
    async def _save(self, api_id: int, ciphertext: str) -> int:
        record = await self.records.save(
            BotAPISettingsModel(api_id=api_id, encrypted_hash=ciphertext)
        )
        return record.api_id

    async def credentials(self) -> BotAPICredentials:
        """Open the saved credential pair for the local Bot API launcher."""
        record = await self.records.current()
        record = self._check_for_existence("scope", "global", record)
        key = self._key()
        try:
            value = decrypt(record.encrypted_hash, key)
        except ValueError:
            raise ConflictException(
                message="The saved Telegram API hash could not be opened",
                message_code="telegram_bot_api_hash_unreadable",
                unique_dict={},
            ) from None
        return BotAPICredentials(record.api_id, SecretStr(value))

    def _key(self) -> str:
        crypto = self.settings.crypto
        if crypto is None or not crypto.encryption_key:
            raise ConflictException(
                message="Configure the credential encryption key",
                message_code="telegram_bot_api_encryption_required",
                unique_dict={},
            )
        return crypto.encryption_key
