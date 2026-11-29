from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.apps.telegram.audience.promotions.domain.models.records import (
    TelegramPromotionModel,
)


class TelegramPromotionTable(TelegramPromotionModel, BaseTable, table=True):
    table_name = "tbl_telegram_promotions"
    __table_args__ = (
        UniqueConstraint(
            "bot_id", "chat_id", name="uq_telegram_promotion_channel"
        ),
        Index("ix_telegram_promotions_active", "bot_id", "active", "id"),
    )
