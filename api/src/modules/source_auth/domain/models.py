from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    CharField,
    JSONField,
    TimestampField,
    VersionField,
)


class SourceAccountModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    provider: str = CharField(24)
    alias: str = CharField(80)
    encrypted_cookies: str = JSONField()
    encryption_key_id: str = CharField(64)
    version: int = VersionField(default=1, server_default="1")
    status: str = CharField(24, default="unverified")
    expires_at: datetime | None = TimestampField(default=None, nullable=True)
    last_verified_at: datetime | None = TimestampField(
        default=None, nullable=True
    )
    last_checked_at: datetime | None = TimestampField(
        default=None, nullable=True
    )
    last_transfer_at: datetime | None = TimestampField(
        default=None, nullable=True
    )
    last_error: str | None = CharField(64, default=None, nullable=True)
    next_check_at: datetime = TimestampField()
    check_token: str | None = CharField(36, default=None, nullable=True)
    check_lease_until: datetime | None = TimestampField(
        default=None, nullable=True
    )
    created_at: datetime = TimestampField()
    updated_at: datetime = TimestampField()
