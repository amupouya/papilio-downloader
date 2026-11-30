from typing import Protocol

from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudSet,
)


class ISoundCloudSetCatalogue(Protocol):
    async def collection(self, url: str) -> SoundCloudSet: ...
