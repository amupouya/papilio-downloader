from papilio.infra.db.dialects.postgresql import JSONBField
from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import ForeignKeyField, TextField
from papilio.infra.db.schema.postgresql import PermutedBigIntField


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
