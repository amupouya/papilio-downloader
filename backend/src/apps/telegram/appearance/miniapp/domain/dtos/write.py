from papilio.schemas.inputs import BaseDTO

from src.apps.telegram.appearance.content.domain.dtos.types import (
    StoredImagePath,
)

from ..enums.templates import MiniAppTemplate
from .types import BrandName, BrandTagline, HEXColor


class MiniAppAppearanceWrite(BaseDTO):
    template: MiniAppTemplate
    brand_name: BrandName | None = None
    tagline: BrandTagline | None = None
    accent: HEXColor | None = None
    light_background: HEXColor | None = None
    dark_background: HEXColor | None = None
    logo: StoredImagePath | None = None
