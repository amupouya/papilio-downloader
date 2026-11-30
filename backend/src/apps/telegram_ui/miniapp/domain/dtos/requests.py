from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import Field, SecretStr, StringConstraints

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.telegram_ui.interaction.domain.enums.search import SearchSource


class MiniAppSessionRequest(BaseDTO):
    init_data: SecretStr = Field(min_length=1, max_length=8192, repr=False)


class MiniAppSearchRequest(BaseDTO):
    source: SearchSource
    query: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    ]


class MiniAppDownloadRequest(BaseDTO):
    request_id: Annotated[IdType, Field(le=2**53 - 1)]
    text: Annotated[str, Field(min_length=1, max_length=65_536)]
    output_format: OutputFormat | None = None


class MiniAppFormatInspectionRequest(BaseDTO):
    text: Annotated[str, Field(min_length=1, max_length=65_536)]


class MiniAppFormatPreferenceWrite(BaseDTO):
    output_format: OutputFormat
