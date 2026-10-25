from papilio.infra.db.table import BaseTable
from sqlalchemy import ForeignKeyConstraint, Index, UniqueConstraint

from src.modules.delivery.domain.models import (
    DeliveryItemModel,
    DeliveryStepModel,
    DeliveryWorkModel,
    TelegramFileModel,
)


class DeliveryItemTable(DeliveryItemModel, BaseTable, table=True):
    __table_args__ = (
        ForeignKeyConstraint(
            ["job_id"], ["tbl_download_jobs.id"], name="fk_delivery_item_job"
        ),
        UniqueConstraint("job_id", "item_index", name="uq_delivery_item"),
        UniqueConstraint("owner_id", "receipt", name="uq_delivery_receipt"),
    )


class TelegramFileTable(TelegramFileModel, BaseTable, table=True):
    __table_args__ = (
        ForeignKeyConstraint(
            ["job_id"], ["tbl_download_jobs.id"], ondelete="CASCADE"
        ),
        Index(
            "ix_telegram_file_lookup",
            "origin_key",
            "profile",
            "bot_id",
            "created_at",
        ),
    )


class DeliveryWorkTable(DeliveryWorkModel, BaseTable, table=True):
    __table_args__ = (
        ForeignKeyConstraint(
            ["job_id"], ["tbl_download_jobs.id"], ondelete="CASCADE"
        ),
        UniqueConstraint(
            "job_id", "artifact_token", name="uq_delivery_work_attempt"
        ),
        Index("ix_delivery_work_lease", "status", "lease_until"),
    )


class DeliveryStepTable(DeliveryStepModel, BaseTable, table=True):
    __table_args__ = (
        ForeignKeyConstraint(
            ["work_id"], ["tbl_delivery_works.id"], ondelete="CASCADE"
        ),
        UniqueConstraint("work_id", "cursor", name="uq_delivery_step"),
    )
