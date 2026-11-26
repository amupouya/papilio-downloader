from src.apps.channels.instagram.stories.app.interfaces.catalogues import (
    IStoriesCatalogue,
)
from src.apps.channels.instagram.stories.domain.selection import (
    check_selected_media,
    check_story_identity,
)
from src.shared.media.results import MediaCollection


class InstagramStories:
    def __init__(self, catalogue: IStoriesCatalogue) -> None:
        self.catalogue = catalogue

    async def story(
        self, username: str, media_id: str | None = None
    ) -> MediaCollection:
        """Resolve one story or all entries in the active story tray."""
        check_story_identity(username, media_id)
        media = await self.catalogue.read(username, media_id)
        check_selected_media(media, media_id)
        return media
