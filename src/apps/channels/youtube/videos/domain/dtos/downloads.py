from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from pydantic import Field, PositiveInt, StringConstraints


class VideoRequest(BaseDTO):
    video_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{11}$")]
    max_height: PositiveInt = Field(le=4320)
