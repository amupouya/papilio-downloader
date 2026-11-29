from papilio.schemas.outputs import BaseOutput

from src.apps.telegram.miniapp_appearance.domain.enums.templates import (
    MiniAppTemplate,
)


class MiniAppAppearanceOutput(BaseOutput):
    template: MiniAppTemplate
    brand_name: str | None
    tagline: str | None
    accent: str | None
    light_background: str | None
    dark_background: str | None
    has_logo: bool
