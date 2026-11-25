from src.apps.channels.instagram.stories.infra.http.mappers import (
    StoryMediaMapper,
)
from src.apps.channels.instagram.stories.infra.http.polling import StoryPolling
from src.shared.media.results import MediaCollection


class InstagramStoryViewer:
    def __init__(self, polling: StoryPolling) -> None:
        self.polling = polling

    async def read(
        self, username: str, media_id: str | None
    ) -> MediaCollection:
        """Read original files from one public story tray."""
        result = await self.polling.search(username)
        return StoryMediaMapper.collection(result, username, media_id)
