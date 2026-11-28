from papilio.infra.db.tools.decorators import transactional

from src.apps.core.media.formats.app.interfaces.preferences import (
    IFormatPreferenceRecords,
)
from src.apps.core.media.formats.domain.options import OutputFormat


class FormatPreferences:
    def __init__(self, records: IFormatPreferenceRecords) -> None:
        self.records = records

    @transactional
    async def read(self, profile_id: int) -> OutputFormat:
        """Read the profile default, using original when absent."""
        result = await self.records.find_format(profile_id)
        return result or OutputFormat.ORIGINAL

    @transactional
    async def save(self, profile_id: int, output_format: OutputFormat) -> None:
        """Persist the selected default for the owning profile."""
        await self.records.save_format(profile_id, output_format)
