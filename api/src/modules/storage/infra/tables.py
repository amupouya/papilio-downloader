from papilio.infra.db.table import BaseTable

from src.modules.storage.domain.models import ArchiveManifestModel


class ArchiveManifestTable(ArchiveManifestModel, BaseTable, table=True):
    pass
