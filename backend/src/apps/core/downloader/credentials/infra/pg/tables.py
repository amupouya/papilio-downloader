from papilio.infra.db.table import BaseTable

from src.apps.core.downloader.credentials.domain.models.db import (
    SourceCredentialModel,
)


class SourceCredentialTable(SourceCredentialModel, BaseTable, table=True):
    pass
