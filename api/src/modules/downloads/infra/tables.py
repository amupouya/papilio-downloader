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
        Index("ix_job_pending", "status", "created_at"),
    )
