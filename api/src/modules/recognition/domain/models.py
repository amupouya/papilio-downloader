from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    CharField,
    JSONField,
    TimestampField,
)


class RecognitionModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    request_key: str = CharField(100)
    status_message_id: int | None = BigIntField(default=None, nullable=True)
    input_value: str = CharField(2048)
    input_kind: str = CharField(12, default="url")
    input_digest: str | None = CharField(64, default=None, nullable=True)
    status: str = CharField(24, default="queued")
    token: str | None = CharField(36, default=None, nullable=True)
    track: dict | None = JSONField(
        default=None, nullable=True, none_as_null=True
    )
    matches: list[dict] = JSONField(default_factory=list)
    error: str | None = CharField(64, default=None, nullable=True)
    created_at: datetime = TimestampField()
