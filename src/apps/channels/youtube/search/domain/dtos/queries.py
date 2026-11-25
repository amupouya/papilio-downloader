from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from pydantic import StringConstraints


class SearchRequest(BaseDTO):
    query: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    ]
