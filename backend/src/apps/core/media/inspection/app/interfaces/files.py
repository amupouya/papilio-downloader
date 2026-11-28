from pathlib import Path
from typing import Protocol

from src.apps.core.media.inspection.domain.results import MediaInspection


class IMediaInspector(Protocol):
    async def inspect(self, path: Path, filename: str) -> MediaInspection: ...
