from dataclasses import dataclass
from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from pydantic import StringConstraints


class MediaSearchRequest(BaseDTO):
    query: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    ]


@dataclass(frozen=True, slots=True)
class MediaHit:
    id: str
    title: str
    url: str
    artist: str | None = None
    duration_seconds: float | None = None
    thumbnail_url: str | None = None
    creator: str | None = None


@dataclass(frozen=True, slots=True)
class MediaSearchPage[Cursor]:
    items: tuple[MediaHit, ...]
    next_cursor: Cursor | None
