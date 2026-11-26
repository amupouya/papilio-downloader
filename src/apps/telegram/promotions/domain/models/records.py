from datetime import datetime

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    ForeignKeyField,
    TextField,
    TimestampField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField


class TelegramPromotionModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    bot_id: int = ForeignKeyField("tbl_telegram_bots.id", ondelete="CASCADE")
    chat_id: int = BigIntField()
    username: str = TextField()
    title: str = TextField()
    banner_url: str | None = TextField(default=None, nullable=True)
    active: bool
    active_since: datetime = TimestampField()
