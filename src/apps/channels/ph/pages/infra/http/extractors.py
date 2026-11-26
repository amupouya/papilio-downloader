from yarl import URL

from src.apps.channels.ph.pages.domain.errors import PageExtractionError
from src.apps.channels.ph.pages.domain.results.media import PageMedia
from src.apps.channels.ph.pages.infra.http.markup import MediaMarkup
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.media import HTML_TYPES, manifest_format
from src.shared.infra.http.streams import body_chunks

_MAX_PAGE_BYTES = 1024 * 1024


class HTMLMediaExtractor:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def extract(self, url: str) -> tuple[PageMedia, ...]:
        """Read bounded public HTML and extract playable media references.

        Args:
            url: Absolute URL of a public page.
        Returns:
            Unique media and manifest URLs in document order.
        Raises:
            PublicHTTPError: HTTP or destination validation failed.
            PageExtractionError: No supported media appears in the page.
        """
        async with self.http.open(url, follow_redirects=True) as response:
            if response.status not in {200, 403}:
                raise PublicHTTPError(
                    HTTPFailure.HTTP_ERROR, status=response.status
                )
            if response.content_type not in HTML_TYPES:
                raise PageExtractionError("expected_html")
            origin = response.url
            encoding = response.charset or "utf-8"
            raw = b"".join(
                [
                    chunk
                    async for chunk in body_chunks(
                        response, max_bytes=_MAX_PAGE_BYTES
                    )
                ]
            )
        try:
            html = raw.decode(encoding, errors="replace")
        except LookupError:
            html = raw.decode("utf-8", errors="replace")
        markup = MediaMarkup()
        markup.feed(html)
        markup.close()
        base = self._resolve(origin, markup.base) or origin
        found: dict[str, PageMedia] = {}
        for value, declared_type in markup.sources:
            target = self._resolve(base, value)
            if target is None:
                continue
            media_type = (
                declared_type.partition(";")[0].strip().lower()
                if declared_type
                else None
            )
            address = str(target)
            found.setdefault(
                address,
                PageMedia(
                    address,
                    media_type,
                    manifest_format(target, media_type or ""),
                ),
            )
        if not found:
            raise PageExtractionError("no_public_media")
        return tuple(found.values())

    def _resolve(self, origin: URL, value: str | None) -> URL | None:
        try:
            result = self.http.urls.redirect(origin, value)
        except PublicHTTPError:
            result = None
        return result
