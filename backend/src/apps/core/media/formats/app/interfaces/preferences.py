from typing import Protocol

from src.apps.core.media.formats.domain.options import OutputFormat


class IFormatPreferenceRecords(Protocol):
    async def find_format(self, profile_id: int) -> OutputFormat | None: ...

    async def save_format(
        self, profile_id: int, output_format: OutputFormat
    ) -> None: ...


class IFormatPreferences(Protocol):
    async def read(self, profile_id: int) -> OutputFormat: ...

    async def save(
        self, profile_id: int, output_format: OutputFormat
    ) -> None: ...
