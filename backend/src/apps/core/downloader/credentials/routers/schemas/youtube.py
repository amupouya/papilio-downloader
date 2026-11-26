from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.schemas.outputs import BaseOutput
from pydantic import Field, SecretStr

from src.apps.core.downloader.credentials.domain.cookies import YouTubeCookies


class YouTubeCookieInput(BaseDTO):
    source: Annotated[
        SecretStr, Field(max_length=YouTubeCookies.max_import_bytes)
    ]


class YouTubeCredentialStatus(BaseOutput):
    registered: bool


class YouTubeCredentialReference(BaseOutput):
    id: int
