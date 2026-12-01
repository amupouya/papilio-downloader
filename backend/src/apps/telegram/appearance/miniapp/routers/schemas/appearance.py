from papilio.schemas.outputs import BaseOutput

from src.apps.telegram.appearance.content.app.helper.images import ImagePath
from src.apps.telegram.appearance.content.domain.models.images import (
    TelegramImageReference,
)
from src.apps.telegram.appearance.miniapp.domain.models.db import (
    MiniAppAppearanceModel,
)

from ...domain.enums.templates import MiniAppTemplate


class AdminMiniAppAppearanceOutput(BaseOutput):
    template: MiniAppTemplate
    brand_name: str | None
    tagline: str | None
    accent: str | None
    light_background: str | None
    dark_background: str | None
    logo: str | None


def appearance_output(
    record: MiniAppAppearanceModel,
) -> AdminMiniAppAppearanceOutput:
    """Map a saved appearance and its admin-owned upload reference."""
    path = None
    if record.logo_file_id is not None:
        path = ImagePath.format(
            TelegramImageReference(record.id, record.logo_file_id)
        )
    return AdminMiniAppAppearanceOutput(
        template=record.template,
        brand_name=record.brand_name,
        tagline=record.tagline,
        accent=record.accent,
        light_background=record.light_background,
        dark_background=record.dark_background,
        logo=path,
    )
