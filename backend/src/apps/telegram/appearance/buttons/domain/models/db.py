from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    EnumField,
    ForeignKeyField,
    TextField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField

from src.apps.telegram.appearance.buttons.domain.enums.style import ButtonStyle


class TelegramButtonModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    bot_id: int = ForeignKeyField("tbl_telegram_bots.id", ondelete="CASCADE")
    key: str = TextField()
    style: ButtonStyle | None = EnumField(
        ButtonStyle, length=7, nullable=True, default=None
    )
    emoji: str | None = TextField(default=None, nullable=True)
    custom_emoji_id: str | None = TextField(default=None, nullable=True)
