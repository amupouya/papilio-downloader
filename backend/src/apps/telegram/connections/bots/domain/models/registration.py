from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    EnumField,
    ForeignKeyField,
    TextField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField

from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
    BotRegistrationStatus,
)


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
