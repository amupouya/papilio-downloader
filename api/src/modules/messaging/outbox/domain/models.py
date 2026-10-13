from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import BoolField, CharField, TimestampField


class OutboxModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    group_name: str = CharField(64)
    kind: str = CharField(64)
    aggregate_id: str = CharField(36)
    acknowledged: bool = BoolField(default=False)
    next_attempt_at: datetime = TimestampField()
    created_at: datetime = TimestampField()
