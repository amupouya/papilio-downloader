from datetime import datetime

from papilio.infra.db.schema.entity import BaseEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    EnumField,
    ForeignKeyField,
    TimestampField,
)

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.shared.enums.channels import DownloadChannel


class DownloadStatModel(BaseEntity):
    """Terminal job result, separate from Telegram delivery receipts."""

    download_id: int = ForeignKeyField(
        "tbl_download_jobs.id", primary_key=True, ondelete="CASCADE"
    )
    observed_at: datetime = TimestampField()
    channel: DownloadChannel | None = EnumField(
        DownloadChannel, length=55, default=None, nullable=True
    )
    status: DownloadStatus = EnumField(DownloadStatus, length=16)
    stored_files: int = BigIntField()
    stored_bytes: int = BigIntField()
