from typing import Annotated, ClassVar

from papilio.schemas.inputs import BaseDTO
from pydantic import Field, PositiveInt, StringConstraints


class VideoRequest(BaseDTO):
    MAX_HEIGHT: ClassVar[int] = 4320

    video_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{11}$")]
    max_height: PositiveInt = Field(default=MAX_HEIGHT, le=MAX_HEIGHT)
    prefer_split: bool = False
