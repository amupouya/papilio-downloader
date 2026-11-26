from src.shared.infra.http.client import REDIRECT_STATUSES, PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.media.errors import MediaSourceError


class PublicLinkExpander:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def expand(
        self,
        url: str,
        *,
        aliases: tuple[str, ...],
        destinations: tuple[str, ...],
    ) -> str:
        """Follow known short hosts until the destination can be handed off."""
        try:
            for _ in range(5):
                target = self.http.urls.parse(url)
                if target.scheme != "https" or target.port != 443:
                    raise MediaSourceError("invalid_source_destination")
                if target.raw_host in destinations:
                    return url
                if target.raw_host not in aliases:
                    raise MediaSourceError("invalid_source_destination")
                async with self.http.open(url) as response:
                    if response.status not in REDIRECT_STATUSES:
                        raise MediaSourceError("short_link_unavailable")
                    url = str(self.http.redirect(response))
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None
        raise MediaSourceError("short_link_redirect_limit")
