from datetime import datetime

from papilio.infra.db.dialects.postgresql import JSONBField
from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    EnumField,
    ForeignKeyField,
    IntField,
    TimestampField,
)
from papilio.infra.db.schema.postgresql import PermutedBigIntField

from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.shared.enums.locales import TelegramLocale


class TelegramDeliveryModel(PersistenceEntity):
    id: int = PermutedBigIntField(primary_key=True)
    bot_id: int = ForeignKeyField("tbl_telegram_bots.id", ondelete="CASCADE")
    profile_id: int = ForeignKeyField(
        "tbl_user_profiles.id", ondelete="CASCADE"
    )
    update_id: int | None = BigIntField(default=None, nullable=True)
    mini_app_request_id: int | None = BigIntField(default=None, nullable=True)
    message_id: int | None = BigIntField(default=None, nullable=True)
    chat_id: int | None = BigIntField(default=None, nullable=True)
    thread_id: int | None = BigIntField(default=None, nullable=True)
    reply_to_message_id: int | None = BigIntField(default=None, nullable=True)
    credit_user: bool = BoolField(default=True, server_default="true")
    locale: TelegramLocale = EnumField(
        TelegramLocale,
        length=2,
        default=TelegramLocale.PERSIAN,
        server_default="fa",
    )
    job_ids: list[int] = JSONBField()
    rejected: int = IntField(default=0, server_default="0")
    status: DeliveryStatus = EnumField(DeliveryStatus, length=12)
    due_at: datetime = TimestampField()
