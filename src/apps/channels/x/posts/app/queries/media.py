from src.apps.channels.x.posts.app.interfaces.catalogues import IXPostCatalogue
from src.apps.channels.x.posts.domain.identities import check_status_id
from src.shared.media.results import MediaCollection


class XPosts:
    def __init__(self, catalogue: IXPostCatalogue) -> None:
        self.catalogue = catalogue

    async def post(self, status_id: str) -> MediaCollection:
        """Read original tweet media in post order."""
        check_status_id(status_id)
        return await self.catalogue.read(
            f"https://x.com/i/web/status/{status_id}"
        )
