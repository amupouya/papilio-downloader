from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from pydantic import StringConstraints

from src.apps.telegram.appearance.content.domain.dtos.images import (
    StoredImagePath,
)

from ..enums.templates import MiniAppTemplate

type BrandName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)
]
type BrandTagline = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
type HEXColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


class MiniAppAppearanceWrite(BaseDTO):
    template: MiniAppTemplate
    brand_name: BrandName | None = None
    tagline: BrandTagline | None = None
    accent: HEXColor | None = None
    light_background: HEXColor | None = None
    dark_background: HEXColor | None = None
    logo: StoredImagePath | None = None
