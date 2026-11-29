from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, text

from src.apps.telegram.connections.webhooks.domain.models.changes import (
    TelegramWebhookChangeModel,
)


class TelegramWebhookChangeTable(
    TelegramWebhookChangeModel, BaseTable, table=True
):
    __table_args__ = (
        Index(
            "uq_telegram_webhook_change_active",
            "bot_id",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
    )
