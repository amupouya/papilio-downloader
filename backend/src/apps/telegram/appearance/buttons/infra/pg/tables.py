from papilio.infra.db.table import BaseTable
from sqlalchemy import UniqueConstraint

from src.apps.telegram.appearance.buttons.domain.models.records import (
    TelegramButtonModel,
)


class TelegramButtonTable(TelegramButtonModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "bot_id", "key", name="uq_tbl_telegram_buttons_bot_id_key"
        ),
    )
