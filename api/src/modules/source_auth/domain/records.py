from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from pydantic import SecretBytes


@dataclass(frozen=True)
class SessionRecord:
    id: str
    provider: str
    alias: str
    version: int
    encrypted_cookies: str = field(repr=False)
    encryption_key_id: str
    status: str
    expires_at: datetime | None
    last_verified_at: datetime | None
    last_checked_at: datetime | None
    last_transfer_at: datetime | None
    last_error: str | None
    next_check_at: datetime
    check_token: str | None
    check_lease_until: datetime | None


@dataclass(frozen=True)
class SessionCredential:
    id: str
    provider: str
    alias: str
    version: int
    cookies: SecretBytes = field(repr=False)


@dataclass(frozen=True)
class ProbeResult:
    outcome: Literal["verified", "login_required", "unavailable"]
    cookies: SecretBytes | None = field(default=None, repr=False)


class SessionFailure(ValueError):
    pass
