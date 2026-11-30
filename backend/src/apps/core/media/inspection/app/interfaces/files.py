from pathlib import Path
from typing import Protocol

from src.apps.core.media.inspection.domain.models.inspection import (
    MediaInspection,
)


class IMediaInspector(Protocol):
    async def inspect(self, path: Path, filename: str) -> MediaInspection: ...
