from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    CharField,
    IntField,
    JSONField,
    TimestampField,
)


class DeliveryItemModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    job_id: str = CharField(36)
    owner_id: int = BigIntField()
    artifact_token: str = CharField(36)
    item_index: int = IntField()
    total_items: int = IntField()
    media: dict | None = JSONField(
        default=None, nullable=True, none_as_null=True
    )
    filename: str = CharField(120)
    source_url: str | None = CharField(2048, default=None, nullable=True)
    origin_url: str | None = CharField(2048, default=None, nullable=True)
    bytes: int = BigIntField()
    status: str = CharField(16, default="pending")
    receipt: int | None = BigIntField(default=None, nullable=True)
    created_at: datetime = TimestampField()


class TelegramFileModel(BaseEntity):
    job_id: str = CharField(36)
    item_index: int = IntField(default=-1)
    total_items: int = IntField(default=1)
    id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    bot_id: int = BigIntField()
    origin_key: str = CharField(64)
    profile: str = CharField(8)
    file_id: str = CharField(512)
    sha256: str = CharField(64)
    filename: str = CharField(120)
    bytes: int = BigIntField()
    public: bool = BoolField(default=False)
    valid: bool = BoolField(default=True)
    media: dict | None = JSONField(default=None, nullable=True)
    source_url: str | None = CharField(2048, default=None, nullable=True)
    created_at: datetime = TimestampField()


class DeliveryWorkModel(BaseEntity):
    public_cache: bool = BoolField(default=False, server_default="0")
    id: str = CharField(36, primary_key=True)
    job_id: str = CharField(36)
    artifact_token: str = CharField(36)
    item_count: int = IntField(default=1)
    cursor: int = IntField(default=0)
    status: str = CharField(16, default="queued")
    references: dict | None = JSONField(default=None, nullable=True)
    attempt_token: str | None = CharField(36, default=None, nullable=True)
    lease_until: datetime | None = TimestampField(default=None, nullable=True)
    created_at: datetime = TimestampField()


class DeliveryStepModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    work_id: str = CharField(36)
    cursor: int = IntField()
