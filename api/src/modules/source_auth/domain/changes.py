from datetime import datetime

from pydantic import BaseModel


class SessionImport(BaseModel):
    id: str
    provider: str
    alias: str
    encrypted_cookies: str
    encryption_key_id: str
    expires_at: datetime | None
    next_check_at: datetime
    created_at: datetime
    updated_at: datetime
    status: str = "unverified"
    last_error: None = None
    last_verified_at: None = None
    last_checked_at: None = None
    check_token: None = None
    check_lease_until: None = None


class CheckClaim(BaseModel):
    check_token: str
    check_lease_until: datetime
    next_check_at: datetime


class SessionUpdate(BaseModel):
    encrypted_cookies: str
    encryption_key_id: str
    expires_at: datetime | None
    version: int
    status: str
    last_verified_at: datetime | None
    last_checked_at: datetime | None
    last_transfer_at: datetime | None
    last_error: str | None
    next_check_at: datetime
    updated_at: datetime
    check_token: None = None
    check_lease_until: None = None
