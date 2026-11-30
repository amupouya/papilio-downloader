from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from src.apps.core.media.conversion.domain.results import FormattedMedia
from src.apps.core.media.formats.domain.options import OutputFormat
from src.shared.media.results import MediaBody


class IFormatConverter(Protocol):
    def open(
        self,
        filename: str,
        mime_type: str,
        body: MediaBody,
        output_format: OutputFormat,
        *,
        resolution: int | None = None,
        on_conversion: Callable[[int], Awaitable[None]] | None = None,
    ) -> AbstractAsyncContextManager[FormattedMedia]: ...
