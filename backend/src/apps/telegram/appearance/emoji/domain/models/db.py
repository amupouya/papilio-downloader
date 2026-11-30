from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    EnumField,
    ForeignKeyField,
    TextField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField
from sqlalchemy import LargeBinary
from sqlmodel import Field

from src.apps.telegram.appearance.emoji.domain.enums.sticker import StickerType
from src.shared.messenger.changes import TelegramChangeStatus


class TelegramEmojiChangeModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    bot_id: int = ForeignKeyField("tbl_telegram_bots.id")
    status: TelegramChangeStatus = EnumField(TelegramChangeStatus, length=11)
    name: str = TextField()
    title: str | None = TextField(default=None, nullable=True)
    kind: StickerType | None = EnumField(
        StickerType, length=12, default=None, nullable=True
    )
    image: bytes | None = Field(default=None, sa_type=LargeBinary, repr=False)
    filename: str = TextField()
    fallback: str = TextField()
