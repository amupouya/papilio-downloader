"""Input types for this capability."""

from typing import Annotated

from pydantic import StringConstraints

type ChannelUsername = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, pattern=r"^@?[A-Za-z][A-Za-z0-9_]{0,31}$"
    ),
]
