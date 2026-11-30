"""Database records for this capability."""

from datetime import datetime

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    EnumField,
    ForeignKeyField,
    TextField,
    TimestampField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField

from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
    BotRegistrationStatus,
)


class TelegramBotModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    telegram_id: int = BigIntField(unique=True)
    name: str = TextField()
    username: str | None = TextField(default=None, nullable=True)
    inline_queries: bool = BoolField(default=False, server_default="false")
    owner_telegram_id: int | None = BigIntField(default=None, nullable=True)
    owner_premium: bool | None = BoolField(default=None, nullable=True)
    connected: bool | None = BoolField(default=None, nullable=True)
    checked_at: datetime = TimestampField()
    ciphertext: str = TextField()


class BotRegistrationModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    status: BotRegistrationStatus = EnumField(
        BotRegistrationStatus, length=9, default=BotRegistrationStatus.QUEUED
    )
    ciphertext: str | None = TextField(default=None, nullable=True)
    owner_telegram_id: int | None = BigIntField(default=None, nullable=True)
    bot_id: int | None = ForeignKeyField(
        "tbl_telegram_bots.id", default=None, nullable=True
    )
    error_code: BotRegistrationError | None = EnumField(
        BotRegistrationError, length=32, default=None, nullable=True
    )
