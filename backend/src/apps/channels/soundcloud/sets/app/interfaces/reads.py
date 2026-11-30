from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudRecording,
)


class ISoundCloudSets(Protocol):
    def collection(
        self, artist: str, slug: str
    ) -> AsyncGenerator[SoundCloudRecording]: ...

    def from_url(self, url: str) -> AsyncGenerator[SoundCloudRecording]: ...
