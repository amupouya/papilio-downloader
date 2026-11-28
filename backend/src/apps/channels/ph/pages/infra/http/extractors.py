from yarl import URL

from src.apps.channels.ph.pages.domain.results.media import (
    PageMedia,
    PageReadFailure,
)
from src.apps.channels.ph.pages.infra.http.markup import MediaMarkup
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.media import HTML_TYPES, manifest_format
from src.shared.infra.http.streams import body_chunks

_MAX_PAGE_BYTES = 1024 * 1024


class HTMLMediaExtractor:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def extract(
        self, url: str
    ) -> tuple[PageMedia, ...] | PageReadFailure:
        """Read bounded public HTML and extract its declared media.

        Args:
            url: Absolute URL of a public page.
        Returns:
            Unique media references in document order, an empty tuple for a
            usable page without media, or a typed page read failure.
        """
        document: tuple[URL, bytes, str] | None = None
        result: tuple[PageMedia, ...] | PageReadFailure = PageReadFailure(
            HTTPFailure.HTTP_ERROR.value
        )
        try:
            async with self.http.open(url, follow_redirects=True) as response:
                if response.status in {200, 403}:
                    if response.content_type in HTML_TYPES:
                        raw = b"".join(
                            [
                                chunk
                                async for chunk in body_chunks(
                                    response, max_bytes=_MAX_PAGE_BYTES
                                )
                            ]
                        )
                        document = (
                            response.url,
                            raw,
                            response.charset or "utf-8",
                        )
                    else:
                        result = PageReadFailure("expected_html")
        except PublicHTTPError as error:
            result = PageReadFailure(error.code.value)
        else:
            if document is not None:
                result = self._parse(*document)
        return result

    def _parse(
        self, origin: URL, raw: bytes, encoding: str
    ) -> tuple[PageMedia, ...] | PageReadFailure:
        try:
            html = raw.decode(encoding, errors="replace")
        except LookupError:
            html = raw.decode("utf-8", errors="replace")
        markup = MediaMarkup()
        markup.feed(html)
        markup.close()
        if markup.exceeds_limit:
            result: tuple[PageMedia, ...] | PageReadFailure = PageReadFailure(
                "too_many_media_sources"
            )
        else:
            result = self._media(origin, markup)
        return result

    def _media(
        self, origin: URL, markup: MediaMarkup
    ) -> tuple[PageMedia, ...]:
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
        return tuple(found.values())

    def _resolve(self, origin: URL, value: str | None) -> URL | None:
        try:
            result = self.http.urls.redirect(origin, value)
        except PublicHTTPError:
            result = None
        return result
