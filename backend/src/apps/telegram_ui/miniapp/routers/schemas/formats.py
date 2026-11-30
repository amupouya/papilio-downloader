from typing import Literal

from papilio.schemas.outputs import BaseOutput

from src.apps.core.media.formats.domain.enums.format import OutputFormat


class MiniAppFormatOptionsOutput(BaseOutput):
    choices: tuple[OutputFormat, ...]
    resolutions: tuple[int, ...]
    status: Literal["available", "undisclosed", "unavailable"]


class MiniAppFormatPreferenceOutput(BaseOutput):
    output_format: OutputFormat
    choices: tuple[OutputFormat, ...]
