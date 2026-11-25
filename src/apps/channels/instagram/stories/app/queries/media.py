import re

from src.apps.channels.instagram.stories.app.interfaces.catalogues import (
    IStoriesCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramStories:
    def __init__(self, catalogue: IStoriesCatalogue) -> None:
        self.catalogue = catalogue

    async def story(
        self, username: str, media_id: str | None = None
    ) -> MediaCollection:
        """Resolve one story or all entries in the active story tray."""
        if username.lower() in {"highlights", "me"} or not re.fullmatch(
            r"[A-Za-z0-9_.]{1,30}", username
        ):
            raise MediaSourceError("invalid_source_identity")
        if media_id is not None and not re.fullmatch(r"[0-9]{1,24}", media_id):
            raise MediaSourceError("invalid_source_identity")
        media = await self.catalogue.read(username, media_id)
        if media_id is not None and len(media.items) != 1:
            raise MediaSourceError("unexpected_story_media")
        return media
