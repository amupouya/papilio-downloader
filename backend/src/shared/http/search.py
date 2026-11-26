from typing import Annotated

from fastapi import HTTPException, Query
from papilio.core.config import Settings
from papilio.errors.exceptions import ValidationException
from papilio.schemas.outputs import BaseOutput
from papilio.security.crypto import decrypt, encrypt
from pydantic import TypeAdapter

SearchContinuation = Annotated[str, Query(min_length=1, max_length=16384)]


class SearchPageMeta(BaseOutput):
    next_cursor: str | None


class MediaHitOutput(BaseOutput):
    id: str
    title: str
    url: str
    artist: str | None
    duration_seconds: float | None
    thumbnail_url: str | None


class SearchCursorToken[Cursor]:
    """Keep provider continuation data private and bound to its source."""

    def __init__(self, source: str, schema: TypeAdapter[Cursor]) -> None:
        self.prefix = f"admin-search/v1/{source}\n"
        self.schema = schema

    def issue(self, cursor: Cursor | None, settings: Settings) -> str | None:
        if cursor is None:
            result = None
        else:
            payload = self.schema.dump_json(cursor).decode()
            result = encrypt(self.prefix + payload, self._key(settings))
        return result

    def read(self, token: str, settings: Settings) -> Cursor:
        try:
            payload = decrypt(token, self._key(settings))
            if not payload.startswith(self.prefix):
                raise ValueError("Mismatched search source")
            return self.schema.validate_json(payload[len(self.prefix) :])
        except ValueError:
            raise ValidationException.get_invalid_input(
                [
                    ValidationException(
                        "Invalid cursor", "invalid_cursor", ["cursor"]
                    )
                ]
            ) from None

    @staticmethod
    def _key(settings: Settings) -> str:
        if settings.crypto is None or not settings.crypto.encryption_key:
            raise HTTPException(503, "Search continuation is not configured")
        return settings.crypto.encryption_key
