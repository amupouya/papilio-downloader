from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from pydantic import Field, Secret


class BotAPIWrite(BaseDTO):
    api_id: Annotated[int, Field(gt=0, le=2_147_483_647)]
    api_hash: Annotated[
        Secret[Annotated[str, Field(pattern=r"^[a-fA-F0-9]{32}$")]],
        Field(repr=False),
    ]
