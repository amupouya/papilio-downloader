from typing import Annotated

from pydantic import (
    AfterValidator,
    HttpUrl,
    Secret,
    StringConstraints,
    UrlConstraints,
)

from ...domain.dtos.validators.urls import (
    WebhookURLs,
)

type WebhookSecret = Secret[
    Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,256}$")]
]
type WebhookURL = Annotated[
    HttpUrl,
    UrlConstraints(allowed_schemes=["https"]),
    AfterValidator(WebhookURLs.check),
]
