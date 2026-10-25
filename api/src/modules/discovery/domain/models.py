from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    CharField,
    JSONField,
    TimestampField,
)


class SearchPageModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    query_key: str = CharField(64)
    platform: str = CharField(16)
    query: str = CharField(200)
    previous_id: str | None = CharField(36, default=None, nullable=True)
    results: list[dict] = JSONField(default_factory=list)
    continuation: dict | None = JSONField(
        default=None, nullable=True, none_as_null=True
    )
    created_at: datetime = TimestampField()
    expires_at: datetime = TimestampField()
