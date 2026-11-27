from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import ForeignKeyField


class TelegramImageModel(BaseEntity):
    file_id: int = ForeignKeyField(
        "tbl_files.id", primary_key=True, ondelete="CASCADE"
    )
    bot_id: int = ForeignKeyField(
        "tbl_telegram_bots.id", ondelete="CASCADE", index=True
    )
