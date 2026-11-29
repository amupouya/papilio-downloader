from papilio.schemas.outputs import BaseOutput

from ...domain.enums.templates import MiniAppTemplate


class AdminMiniAppAppearanceOutput(BaseOutput):
    template: MiniAppTemplate
    brand_name: str | None
    tagline: str | None
    accent: str | None
    light_background: str | None
    dark_background: str | None
    logo: str | None
