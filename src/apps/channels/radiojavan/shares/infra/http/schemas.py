from typing import Annotated

from pydantic import BaseModel, Field


class Deeplink(BaseModel):
    type: str
    id: Annotated[int, Field(strict=True, gt=0)] | str
    subtype: str | None = None
