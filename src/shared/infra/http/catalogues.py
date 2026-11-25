from collections.abc import Mapping
from json import loads

from anyio import fail_after

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.streams import body_chunks
from src.shared.media.errors import MediaSourceError


class CatalogueHTTP:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def read(
        self,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        max_bytes: int = 4 * 1024 * 1024,
    ) -> bytes:
        """Read one bounded public catalogue reply with scoped headers."""
        try:
            with fail_after(12):
                async with self.http.request(
                    "GET", url, headers=headers
                ) as response:
                    if response.status != 200:
                        raise MediaSourceError(
                            f"catalogue_http_{response.status}"
                        )
                    return b"".join(
                        [
                            chunk
                            async for chunk in body_chunks(
                                response, max_bytes=max_bytes
                            )
                        ]
                    )
        except TimeoutError:
            raise MediaSourceError("catalogue_timeout") from None
        except PublicHTTPError as error:
            raise MediaSourceError(error.code.value) from None

    async def object(
        self, url: str, *, headers: Mapping[str, str] | None = None
    ) -> dict[str, object]:
        """Decode a bounded catalogue JSON object and reject other replies."""
        body = await self.read(url, headers=headers)
        try:
            result = loads(body)
        except (ValueError, RecursionError):
            raise MediaSourceError("invalid_catalogue_response") from None
        if not isinstance(result, dict):
            raise MediaSourceError("invalid_catalogue_response")
        return result
