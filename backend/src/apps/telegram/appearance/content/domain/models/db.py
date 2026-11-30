"""Database records for this capability."""

from papilio.infra.db.dialects.postgresql import JSONBField
from papilio.infra.db.schema.entity import BaseEntity, PersistenceEntity
from papilio.infra.db.schema.fields import ForeignKeyField, TextField
from papilio.infra.db.schema.postgresql import PermutedBigIntField


class TelegramImageModel(BaseEntity):
    file_id: int = ForeignKeyField(
        "tbl_files.id", primary_key=True, ondelete="CASCADE"
    )
    bot_id: int = ForeignKeyField(
        "tbl_telegram_bots.id", ondelete="CASCADE", index=True
    )


class TelegramContentModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    bot_id: int = ForeignKeyField(
        "tbl_telegram_bots.id", ondelete="CASCADE", unique=True
    )
    texts: dict[str, str] = JSONBField()
    images: dict[str, str] = JSONBField()


class TelegramContentPresetModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    key: str = TextField(unique=True)
    texts: dict[str, str] = JSONBField()
    buttons: dict[str, dict[str, str | None]] = JSONBField(
        default_factory=dict
    )
