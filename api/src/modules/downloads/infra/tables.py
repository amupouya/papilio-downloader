from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.modules.downloads.domain.models import (
    AdmissionGuardModel,
    DownloadJobModel,
)


class AdmissionGuardTable(AdmissionGuardModel, BaseTable, table=True):
    pass


class DownloadJobTable(DownloadJobModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("owner_id", "request_key", name="uq_job_request"),
        Index("ix_job_parent", "parent_id", "parent_position", unique=True),
        Index("ix_job_pending", "status", "created_at"),
        Index("ix_download_prepare_event", "prepare_event_id", unique=True),
        Index("ix_download_waiting", "status", "waiting_for"),
        Index(
            "ix_download_shared",
            "url",
            "profile",
            "status",
            mysql_length={"url": 191},
        ),
        Index(
            "ix_job_cache",
            "owner_id",
            "status",
            "url",
            "created_at",
            mysql_length={"url": 191},
        ),
    )
