"""Input types for this capability."""

from typing import Annotated

from pydantic import StringConstraints

type BrandName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)
]

type BrandTagline = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]

type HEXColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
