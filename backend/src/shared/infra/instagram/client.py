from re import fullmatch
from typing import Literal

from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.http.client import REDIRECT_STATUSES, PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.instagram.mappers import InstagramEmbedMapper
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramEmbed:
    def __init__(
        self, http: CatalogueHTTP, transport: PublicHTTPClient
    ) -> None:
        self.http = http
        self.transport = transport

    async def read(
        self, page: Literal["p", "reel"], code: str
    ) -> MediaCollection | None:
        """Read public media without a session, if an embed is available."""
        try:
            body = await self.http.read(
                f"https://www.instagram.com/{page}/{code}/embed/"
            )
        except MediaSourceError as error:
            if str(error) not in {
                "catalogue_http_302",
                "catalogue_http_403",
                "catalogue_http_404",
            }:
                raise
            result = None
        else:
            result = InstagramEmbedMapper.collection(body, code)
        return result

    async def shared(
        self, page: Literal["p", "reel"], code: str
    ) -> MediaCollection | None:
        """Resolve a public share to its matching post or Reel embed."""
        url = f"https://www.instagram.com/share/{page}/{code}/"
        result = None
        try:
            for _ in range(4):
                async with self.transport.request("GET", url) as response:
                    if response.status not in REDIRECT_STATUSES:
                        break
                    target = self.transport.redirect(response)
                if target.scheme != "https" or target.raw_host not in {
                    "www.instagram.com",
                    "instagram.com",
                }:
                    raise MediaSourceError("invalid_instagram_share")
                if match := fullmatch(
                    rf"/{page}/([A-Za-z0-9_-]{{4,32}})/?", target.path
                ):
                    result = await self.read(page, match[1])
                    break
                url = str(target)
            else:
                raise MediaSourceError("instagram_share_redirect_limit")
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None
        return result
