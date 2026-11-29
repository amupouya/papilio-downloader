from src.apps.telegram.appearance.content.domain.dtos.images import (
    TelegramImageReference,
)

from ...domain.models.records import MiniAppAppearanceModel
from ..schemas.records import AdminMiniAppAppearanceOutput


class MiniAppAppearanceMapper:
    @staticmethod
    def admin(record: MiniAppAppearanceModel) -> AdminMiniAppAppearanceOutput:
        """Map a saved appearance and its admin-owned upload reference."""
        path = None
        if record.logo_file_id is not None:
            path = TelegramImageReference(record.id, record.logo_file_id).path
        return AdminMiniAppAppearanceOutput(
            template=record.template,
            brand_name=record.brand_name,
            tagline=record.tagline,
            accent=record.accent,
            light_background=record.light_background,
            dark_background=record.dark_background,
            logo=path,
        )
