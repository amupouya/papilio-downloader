from datetime import datetime

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    ForeignKeyField,
    TimestampField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField


class TelegramMembershipModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    promotion_id: int = ForeignKeyField(
        "tbl_telegram_promotions.id", ondelete="CASCADE"
    )
    telegram_user_id: int = BigIntField()
    is_member: bool
    observed_at: datetime = TimestampField()
    update_id: int | None = BigIntField(default=None, nullable=True)


class TelegramMembershipEventModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    promotion_id: int = ForeignKeyField(
        "tbl_telegram_promotions.id", ondelete="CASCADE"
    )
    telegram_user_id: int = BigIntField()
    is_member: bool
    observed_at: datetime = TimestampField()
    update_id: int = BigIntField()
