from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.apps.telegram_ui.deliveries.domain.models.records import (
    TelegramDeliveryModel,
)


class TelegramDeliveryTable(TelegramDeliveryModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "bot_id", "update_id", name="uq_telegram_delivery_update"
        ),
        UniqueConstraint(
            "bot_id",
            "profile_id",
            "mini_app_request_id",
            name="uq_telegram_delivery_mini_app",
        ),
        Index("ix_telegram_delivery_due", "status", "due_at", "id"),
    )
