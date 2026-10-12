import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.config.settings import Runtime
from src.modules.source_auth.domain.records import SessionFailure


class AccountCipher:
    def __init__(self, config: Runtime):
        self.config = config

    def cipher(self) -> AESGCM:
        if self.config.source_session_key is None:
            raise SessionFailure("source_auth_unavailable")
        try:
            key = base64.urlsafe_b64decode(
                self.config.source_session_key.get_secret_value() + "==="
            )
            if len(key) != 32:
                raise ValueError
            return AESGCM(key)
        except ValueError:
            raise SessionFailure("source_auth_unavailable") from None

    def seal(self, value: bytes, provider: str, alias: str) -> str:
        nonce = os.urandom(12)
        encrypted = self.cipher().encrypt(
            nonce, value, self.context(provider, alias)
        )
        return base64.urlsafe_b64encode(nonce + encrypted).decode()

    def open(
        self, value: str, key_id: str, provider: str, alias: str
    ) -> bytes:
        if key_id != self.config.source_session_key_id:
            raise SessionFailure("source_auth_unavailable")
        try:
            payload = base64.urlsafe_b64decode(value)
            return self.cipher().decrypt(
                payload[:12], payload[12:], self.context(provider, alias)
            )
        except SessionFailure:
            raise
        except (InvalidTag, ValueError):
            raise SessionFailure("source_auth_integrity") from None

    @staticmethod
    def context(provider: str, alias: str) -> bytes:
        return f"papilio-downloader/source-auth/v1/{provider}/{alias}".encode()
