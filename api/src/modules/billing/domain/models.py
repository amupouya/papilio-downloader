from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity, IdentifiedEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    CharField,
    ForeignKeyField,
    IntField,
    TimestampField,
)


class SubscriberModel(BaseEntity):
    owner_id: int = BigIntField(primary_key=True)
    anchor: datetime = TimestampField()


class QuotaBucketModel(IdentifiedEntity):
    owner_id: int = ForeignKeyField("tbl_subscribers.owner_id")
    period_number: int = IntField()
    limit_bytes: int = BigIntField()
    consumed: int = BigIntField(default=0)
    reserved: int = BigIntField(default=0)
    expires_at: datetime = TimestampField()


class QuotaReservationModel(BaseEntity):
    job_id: str = CharField(36, primary_key=True)
    bucket_id: int = ForeignKeyField("tbl_quota_buckets.id")
    amount: int = BigIntField()
    consumed: int = BigIntField(default=0)
    state: str = CharField(16, default="held")
    exempt: bool = BoolField(default=False, server_default="0")
