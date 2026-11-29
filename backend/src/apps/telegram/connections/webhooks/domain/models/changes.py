from papilio.infra.db.dialects.postgresql import JSONBField
from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    EnumField,
    ForeignKeyField,
    TextField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField

from src.shared.messenger.changes import TelegramChangeStatus


class TelegramWebhookChangeModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    bot_id: int = ForeignKeyField("tbl_telegram_bots.id")
    status: TelegramChangeStatus = EnumField(TelegramChangeStatus, length=11)
    url: str | None = TextField(default=None, nullable=True)
    allowed_updates: list[str] = JSONBField()
    secret_ciphertext: str | None = TextField(default=None, nullable=True)
