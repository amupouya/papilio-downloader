"""Input types for this capability."""

from typing import Annotated

from pydantic import HttpUrl, UrlConstraints

type HTTPSUrl = Annotated[HttpUrl, UrlConstraints(allowed_schemes=["https"])]
