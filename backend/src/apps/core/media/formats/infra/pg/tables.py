from papilio.infra.db.table import BaseTable

from src.apps.core.media.formats.domain.models.preferences import (
    FormatPreferenceModel,
)


class FormatPreferenceTable(FormatPreferenceModel, BaseTable, table=True):
    pass
