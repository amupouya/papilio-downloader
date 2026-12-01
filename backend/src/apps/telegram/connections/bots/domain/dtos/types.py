"""Input types for this capability."""

from typing import Annotated

from pydantic import Secret, StringConstraints

type BotToken = Secret[
    Annotated[
        str,
        StringConstraints(
            pattern=r"^[0-9]+:[A-Za-z0-9_-]+$",
        ),
    ]
]
