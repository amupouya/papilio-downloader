from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.core.media.formats.domain.models.preferences import (
    FormatPreferenceModel,
)
from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.media.formats.infra.pg.tables import (
    FormatPreferenceTable,
)


class FormatPreferenceRepository(
    PGPersistenceRepository[FormatPreferenceModel]
):
    table = FormatPreferenceTable

    async def find_format(self, profile_id: int) -> OutputFormat | None:
        """Read one stored default for the supplied profile."""
        response = await self.uow.execute(
            select(col(self.table.output_format)).where(
                col(self.table.id) == profile_id
            )
        )
        return response.scalar_one_or_none()

    async def save_format(
        self, profile_id: int, output_format: OutputFormat
    ) -> None:
        """Create or replace the preference using one owner-scoped upsert."""
        columns = FormatPreferenceTable.__table__.c
        await self.upsert(
            FormatPreferenceModel(id=profile_id, output_format=output_format),
            conflict_columns=[columns.id],
            update_columns=[columns.output_format],
            changes={columns.updated_at: func.now()},
        )
