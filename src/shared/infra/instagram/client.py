from typing import Literal

from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.instagram.mappers import InstagramEmbedMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramEmbed:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def read(
        self, page: Literal["p", "reel"], code: str
    ) -> MediaCollection | None:
        """Read public media without a session, if an embed is available."""
        try:
            body = await self.http.read(
                f"https://www.instagram.com/{page}/{code}/embed/"
            )
        except MediaSourceError as error:
            if str(error) in {
                "catalogue_http_302",
                "catalogue_http_403",
                "catalogue_http_404",
            }:
                return None
            raise
        return InstagramEmbedMapper.collection(body, code)
