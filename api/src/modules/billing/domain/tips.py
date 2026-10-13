from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    CharField,
    IntField,
    TimestampField,
)


class TipGuardModel(BaseEntity):
    id: int = IntField(primary_key=True)
    offset: int = IntField(default=0)


class TipModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    request_key: str = CharField(100)
    amount: int = IntField()
    terms: str = CharField(32)
    state: str = CharField(16, default="pending")
    checkout_id: str | None = CharField(128, default=None, nullable=True)
    charge_id: str | None = CharField(255, default=None, nullable=True)
    refunded: bool = BoolField(default=False)
    created_at: datetime = TimestampField()


class PaymentSupportModel(BaseEntity):
    id: str = CharField(36, primary_key=True)
    owner_id: int = BigIntField()
    text: str = CharField(2000)
    created_at: datetime = TimestampField()


class TipRefundModel(BaseEntity):
    charge_id: str = CharField(255, primary_key=True)
    owner_id: int = BigIntField()
    amount: int = IntField()


class TipRejected(ValueError):
    pass
