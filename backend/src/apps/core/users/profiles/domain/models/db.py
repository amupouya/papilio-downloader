"""Telegram bot profiles, separate from operator accounts."""

from datetime import datetime

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    CharField,
    TimestampField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField


class UserProfileModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    telegram_user_id: int = BigIntField(unique=True)
    first_name: str = CharField(255)
    last_name: str | None = CharField(255, nullable=True, default=None)
    username: str | None = CharField(255, nullable=True, default=None)
    last_started_at: datetime | None = TimestampField(
        default=None, nullable=True
    )
