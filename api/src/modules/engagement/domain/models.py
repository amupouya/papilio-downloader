from datetime import date, datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    CharField,
    DateField,
    IntField,
    TimestampField,
)


class AudienceModel(BaseEntity):
    owner_id: int = BigIntField(primary_key=True)
    enabled: bool = BoolField(default=True)
    blocked: bool = BoolField(default=False)


class ReminderCampaignModel(BaseEntity):
    id: str = CharField(32, primary_key=True)
    kind: str = CharField(8)
    day: date = DateField()
    channel: str = CharField(40)
    ceiling: int = BigIntField()
    cursor: int = BigIntField(default=0)
    batch: int = IntField(default=0)
    planned: bool = BoolField(default=False)
    next_batch_at: datetime = TimestampField()
    deadline: datetime = TimestampField()


class ReminderDeliveryModel(BaseEntity):
    id: str = CharField(64, primary_key=True)
    campaign_id: str = CharField(32)
    owner_id: int = BigIntField()
    kind: str = CharField(8)
    channel: str = CharField(40)
    batch: int = IntField()
    status: str = CharField(16, default="queued")
    due_at: datetime = TimestampField()
    deadline: datetime = TimestampField()
    token: str | None = CharField(36, default=None, nullable=True)
    lease_until: datetime | None = TimestampField(default=None, nullable=True)
    receipt: int | None = BigIntField(default=None, nullable=True)
