from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import ForeignKeyField, TextField
from papilio.infra.db.schema.postgresql import PermutedBigIntField


class TelegramSettingModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    bot_id: int = ForeignKeyField(
        "tbl_telegram_bots.id", ondelete="CASCADE", unique=True
    )
    name: str = TextField()
    description: str | None = TextField(default=None, nullable=True)
    mini_app_url: str | None = TextField(default=None, nullable=True)
