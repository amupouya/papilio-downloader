from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from pydantic import Field, HttpUrl, UrlConstraints

type HTTPSUrl = Annotated[HttpUrl, UrlConstraints(allowed_schemes=["https"])]


class TelegramSettingWrite(BaseDTO):
    name: Annotated[str, Field(min_length=1, max_length=64)]
    description: Annotated[str, Field(max_length=512)] | None = None
    mini_app_url: HTTPSUrl | None = None
    delete_after_save: bool = False
    ph_delete_after_seconds: (
        Annotated[int, Field(strict=True, ge=1, le=86_400)] | None
    ) = None
