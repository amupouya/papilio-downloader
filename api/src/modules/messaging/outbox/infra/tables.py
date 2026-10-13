from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.modules.messaging.outbox.domain.models import OutboxModel


class OutboxTable(OutboxModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "group_name", "kind", "aggregate_id", name="uq_outbox_event"
        ),
        Index("ix_outbox_due", "acknowledged", "next_attempt_at"),
    )
