"""Signing and verification of typed application credentials."""

from datetime import timedelta
from typing import Protocol

from papilio.security.tokens import TokenType

from src.apps.core.access.tokens.domain.models.issued import IssuedToken
from src.apps.core.access.tokens.domain.models.tokens import (
    TokenIdentity,
    VerifiedToken,
)


class ITokenCodec(Protocol):
    def encode(
        self,
        identity: TokenIdentity,
        *,
        kind: TokenType,
        expires_in: timedelta,
    ) -> IssuedToken:
        """Sign claims with the requested credential kind and lifetime."""
        ...

    def decode(
        self, token: str, *, audience: str, kind: TokenType
    ) -> VerifiedToken:
        """Return validated claims or raise the native authorization error."""
        ...
