from papilio.infra.db.table import BaseTable

from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)


class DownloadJobTable(DownloadJobModel, BaseTable, table=True):
    pass
