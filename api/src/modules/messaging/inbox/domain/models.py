from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import BoolField, CharField, TimestampField


class InboxModel(BaseEntity):
    message_id: str = CharField(36, primary_key=True)
    group_name: str = CharField(64, primary_key=True)
    token: str = CharField(36)
    completed: bool = BoolField(default=False)
    lease_until: datetime = TimestampField()
