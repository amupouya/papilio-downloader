"""Input types for this capability."""

from typing import Annotated

from pydantic import (
    HttpUrl,
    Secret,
    StringConstraints,
    UrlConstraints,
)

type WebhookSecret = Secret[
    Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,256}$")]
]

type WebhookURL = Annotated[
    HttpUrl,
    UrlConstraints(allowed_schemes=["https"]),
]
