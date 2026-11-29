from papilio.core.config import Settings
from papilio.security.crypto import decrypt, encrypt
from pydantic import Secret, SecretStr

from src.apps.telegram.connections.bots.domain.errors import (
    TelegramAccountError,
)


class TelegramCredentials:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def seal(self, token: Secret[str] | SecretStr) -> str:
        """Encrypt the bot token using the configured credential key.

        Args:
            token: Bot credential.
        Returns:
            Ciphertext suitable for storage.
        Raises:
            TelegramAccountError: The encryption key is unavailable.
        """
        return encrypt(token.get_secret_value(), self._key())

    def open(self, ciphertext: str) -> SecretStr:
        """Open one credential for a scoped Bot API operation.

        Args:
            ciphertext: Stored encrypted bot token.
        Returns:
            Native secret value.
        Raises:
            TelegramAccountError: The token cannot be opened.
        """
        try:
            value = decrypt(ciphertext, self._key())
        except ValueError:
            raise TelegramAccountError(
                message="Stored Telegram credential could not be opened",
                message_code="telegram_bot_token_unreadable",
                status_code=503,
            ) from None
        return SecretStr(value)

    def _key(self) -> str:
        crypto = self.settings.crypto
        if crypto is None or not crypto.encryption_key:
            raise TelegramAccountError(
                message="Telegram credential encryption is not configured",
                message_code="telegram_bot_encryption_required",
                status_code=503,
            )
        return crypto.encryption_key
