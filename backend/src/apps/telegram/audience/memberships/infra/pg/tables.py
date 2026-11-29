from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.apps.telegram.audience.memberships.domain.models.records import (
    TelegramMembershipEventModel,
    TelegramMembershipModel,
)


class TelegramMembershipTable(TelegramMembershipModel, BaseTable, table=True):
    table_name = "tbl_telegram_memberships"
    __table_args__ = (
        UniqueConstraint(
            "promotion_id",
            "telegram_user_id",
            name="uq_telegram_membership_user",
        ),
    )


class TelegramMembershipEventTable(
    TelegramMembershipEventModel, BaseTable, table=True
):
    table_name = "tbl_telegram_membership_events"
    __table_args__ = (
        UniqueConstraint(
            "promotion_id",
            "observed_at",
            "update_id",
            name="uq_telegram_membership_event",
        ),
        Index(
            "ix_telegram_membership_events_user",
            "promotion_id",
            "telegram_user_id",
            "observed_at",
            "update_id",
        ),
    )
