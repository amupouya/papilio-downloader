from papilio.infra.db.table import BaseTable
from sqlalchemy import ForeignKeyConstraint, Index, UniqueConstraint

from src.modules.engagement.domain.models import (
    AudienceModel,
    ReminderCampaignModel,
    ReminderDeliveryModel,
)


class AudienceTable(AudienceModel, BaseTable, table=True):
    pass


class ReminderCampaignTable(ReminderCampaignModel, BaseTable, table=True):
    __table_args__ = (UniqueConstraint("kind", "day"),)


class ReminderDeliveryTable(ReminderDeliveryModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("campaign_id", "owner_id"),
        ForeignKeyConstraint(["campaign_id"], ["tbl_reminder_campaigns.id"]),
        ForeignKeyConstraint(["owner_id"], ["tbl_audiences.owner_id"]),
        Index("ix_reminder_due", "status", "due_at"),
    )
