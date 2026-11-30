from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudRecording,
)


class ISoundCloudShares(Protocol):
    def short_link(self, code: str) -> AsyncGenerator[SoundCloudRecording]: ...
