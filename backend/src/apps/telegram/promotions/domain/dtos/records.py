from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import PageType, PerPageType
from pydantic import HttpUrl, StringConstraints, UrlConstraints
from pydantic_core import MISSING

type ChannelUsername = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, pattern=r"^@?[A-Za-z][A-Za-z0-9_]{0,31}$"
    ),
]
type BannerURL = Annotated[HttpUrl, UrlConstraints(allowed_schemes=["https"])]


class PromotionWrite(BaseDTO):
    username: ChannelUsername
    banner_url: BannerURL | None = None
    active: bool = True


class PromotionPatch(BaseDTO):
    banner_url: BannerURL | None | MISSING = MISSING
    active: bool | MISSING = MISSING


class PromotionPage(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
