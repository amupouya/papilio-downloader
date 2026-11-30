from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func

from src.apps.telegram.appearance.miniapp.domain.models.db import (
    MiniAppAppearanceModel,
)

from ..tables import MiniAppAppearanceTable


class MiniAppAppearanceRepository(
    PGPersistenceRepository[MiniAppAppearanceModel]
):
    table = MiniAppAppearanceTable

    async def save(
        self, record: MiniAppAppearanceModel
    ) -> MiniAppAppearanceModel:
        """Upsert an appearance under its local bot ID.

        Args:
            record: Valid appearance and its owning bot ID.

        Returns:
            The persisted appearance.
        """
        columns = MiniAppAppearanceTable.__table__.c
        saved = await self.upsert(
            record,
            conflict_columns=[columns.id],
            update_columns=[
                columns.template,
                columns.brand_name,
                columns.tagline,
                columns.accent,
                columns.light_background,
                columns.dark_background,
                columns.logo_file_id,
            ],
            changes={columns.updated_at: func.now()},
        )
        return saved
