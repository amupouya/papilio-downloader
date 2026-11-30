from papilio.infra.db.table import BaseTable
from sqlalchemy import Index

from src.apps.core.downloader.stats.domain.models.db import DownloadStatModel


class DownloadStatTable(DownloadStatModel, BaseTable, table=True):
    __table_args__ = (
        Index("ix_download_stats_time", "observed_at"),
        Index("ix_download_stats_channel_time", "channel", "observed_at"),
    )
