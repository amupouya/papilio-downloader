from anyio import fail_after

from src.apps.core.downloader.links.domain.errors import LinkError
from src.shared.infra.http.client import REDIRECT_STATUSES, PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError


class LinkRedirect:
    _TIMEOUT_SECONDS = 10

    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def location(self, url: str) -> str:
        """Read a public redirect without downloading its destination."""
        try:
            with fail_after(self._TIMEOUT_SECONDS):
                async with self.http.open(url) as response:
                    if response.status not in REDIRECT_STATUSES:
                        raise LinkError("short_link_unavailable")
                    return str(self.http.redirect(response))
        except TimeoutError:
            raise LinkError("short_link_timeout") from None
        except PublicHTTPError as error:
            raise LinkError(error.code.value) from None
