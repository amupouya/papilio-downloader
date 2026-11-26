from papilio.infra.db.table import BaseTable
from sqlalchemy import Index

from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)


class DownloadJobTable(DownloadJobModel, BaseTable, table=True):
    __table_args__ = (
        Index("ix_tbl_download_jobs_recovery", "status", "updated_at", "id"),
    )
