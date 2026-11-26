from papilio.infra.db.tools.decorators import transactional
from papilio.infra.db.transaction import active_transaction
from papilio.security.crypto import decrypt, encrypt
from pydantic import SecretStr

from src.apps.core.downloader.credentials.app.interfaces.cache import (
    IYouTubeCredentialCache,
)
from src.apps.core.downloader.credentials.app.interfaces.records import (
    ICredentialRecords,
)
from src.apps.core.downloader.credentials.domain.cookies import YouTubeCookies
from src.apps.core.downloader.credentials.domain.errors import CredentialError
from src.shared.enums.channels import DownloadChannel


class YouTubeCredentials:
    ttl = 60

    def __init__(
        self,
        records: ICredentialRecords,
        cache: IYouTubeCredentialCache,
        key: str | None,
    ) -> None:
        self.records = records
        self.cache = cache
        self.key = key

    async def register(self, source: SecretStr) -> int:
        """Encrypt filtered cookies and replace the record atomically."""
        if active_transaction() is not None:
            raise CredentialError("credential_requires_own_transaction")
        selected = YouTubeCookies.select(source)
        ciphertext = encrypt(selected.get_secret_value(), self._require_key())
        identifier = await self._save(ciphertext)
        await self.cache.forget()
        return identifier

    @transactional
    async def _save(self, ciphertext: str) -> int:
        identifier = await self.records.replace(
            DownloadChannel.YOUTUBE, ciphertext
        )
        return identifier

    async def load(self) -> SecretStr:
        """Materialize the credential for one explicit operator operation."""
        value = await self.find()
        if value is None:
            raise CredentialError("youtube_cookies_missing")
        return value

    async def find(self) -> SecretStr | None:
        """Return the registered cookie snapshot, or None when absent."""
        key = self._require_key()
        use_cache = active_transaction() is None
        cached = await self.cache.find() if use_cache else None
        value = None
        if cached is not None:
            try:
                value = SecretStr(decrypt(cached, key))
            except ValueError:
                await self.cache.forget()
        if value is None:
            ciphertext = await self.records.ciphertext(DownloadChannel.YOUTUBE)
            if ciphertext is not None:
                try:
                    value = SecretStr(decrypt(ciphertext, key))
                except ValueError:
                    raise CredentialError(
                        "youtube_cookies_unreadable"
                    ) from None
                if use_cache:
                    await self.cache.store(ciphertext, self.ttl)
        return value

    async def registered(self) -> bool:
        """Check for a stored session without retrieving or decrypting it."""
        result = await self.records.has_credential(DownloadChannel.YOUTUBE)
        return result

    def _require_key(self) -> str:
        if not self.key:
            raise CredentialError("credential_encryption_key_required")
        return self.key
