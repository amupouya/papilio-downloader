from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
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
