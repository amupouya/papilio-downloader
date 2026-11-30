from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.channels.soundcloud.sets.domain.members import (
    SoundCloudRecording,
)


class ISoundCloudShares(Protocol):
    def short_link(self, code: str) -> AsyncGenerator[SoundCloudRecording]: ...
