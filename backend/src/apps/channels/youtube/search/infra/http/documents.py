import re
from itertools import islice
from json import JSONDecoder

from src.apps.channels.youtube.search.infra.http.schemas import (
    FirstPage,
    WebConfiguration,
)

_INITIAL_DATA = re.compile(
    r"""(?:\bytInitialData\s*=|window\s*\[\s*["']ytInitialData["']\s*\]\s*=|<script\b[^>]*\bid=["']yt-initial-data["'][^>]*>)\s*(?=\{)"""
)
_CONFIGURATION = re.compile(r"\bytcfg\.set\s*\(\s*(?=\{)")


class SearchDocument:
    @staticmethod
    def read(body: bytes) -> tuple[FirstPage, WebConfiguration] | None:
        """Read browser data from public HTML, or None for unusable markup."""
        html = body.decode("utf-8", errors="replace")
        match = _INITIAL_DATA.search(html)
        result = None
        if match is not None:
            decoder = JSONDecoder()
            try:
                data, _ = decoder.raw_decode(html, match.end())
                page = FirstPage.model_validate(data)
            except (ValueError, RecursionError):
                pass
            else:
                result = page, SearchDocument._configuration(html, decoder)
        return result

    @staticmethod
    def _configuration(html: str, decoder: JSONDecoder) -> WebConfiguration:
        version = None
        visitor_data = None
        for location in islice(_CONFIGURATION.finditer(html), 8):
            try:
                data, _ = decoder.raw_decode(html, location.end())
                fragment = WebConfiguration.model_validate(data)
            except (ValueError, RecursionError):
                continue
            version = fragment.version or version
            visitor_data = fragment.visitor_data or visitor_data
        return WebConfiguration.model_construct(
            version=version, visitor_data=visitor_data
        )
