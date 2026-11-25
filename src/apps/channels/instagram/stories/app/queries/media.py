import re

from src.apps.channels.instagram.catalogue.domain.identities import (
    check_media_id,
)
from src.apps.channels.instagram.catalogue.interfaces import (
    IInstagramCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramStories:
    def __init__(self, catalogue: IInstagramCatalogue) -> None:
        self.catalogue = catalogue

    async def story(
        self, username: str, media_id: str | None = None
    ) -> MediaCollection:
        """Resolve one story or all entries in the active story tray."""
        if username.lower() in {"highlights", "me"} or not re.fullmatch(
            r"[A-Za-z0-9_.]{1,30}", username
        ):
            raise MediaSourceError("invalid_source_identity")
        url = f"https://www.instagram.com/stories/{username}/"
        if media_id is not None:
            check_media_id(media_id)
            url += f"{media_id}/"
        media = await self.catalogue.read(url)
        if media_id is not None and len(media.items) != 1:
            raise MediaSourceError("unexpected_story_media")
        return media
