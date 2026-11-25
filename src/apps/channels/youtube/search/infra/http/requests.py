from json import dumps

from yarl import URL

from src.apps.channels.youtube.search.domain.results.pages import SearchCursor

_ORIGIN = URL("https://www.youtube.com")
_HEADERS = {
    "Accept-Language": "en-US,en;q=0.9",
    "User-Agent": "Mozilla/5.0",
}


class SearchHTTP:
    @staticmethod
    def first_url(query: str) -> str:
        """Encode one public search phrase for the first results page."""
        return str(
            (_ORIGIN / "results").with_query(search_query=query, hl="en")
        )

    @staticmethod
    def next_url() -> str:
        """Return the fixed provider continuation endpoint."""
        return str(
            (_ORIGIN / "youtubei/v1/search").with_query(prettyPrint="false")
        )

    @staticmethod
    def first_headers() -> dict[str, str]:
        """Request the public search HTML in the mapper's language."""
        return {**_HEADERS, "Accept": "text/html"}

    @staticmethod
    def next_headers(cursor: SearchCursor) -> dict[str, str]:
        """Preserve client identity and visitor context on continuation."""
        headers = {
            **_HEADERS,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Origin": str(_ORIGIN.origin()),
            "X-YouTube-Client-Name": "1",
            "X-YouTube-Client-Version": cursor.client_version,
        }
        if cursor.visitor_data is not None:
            headers["X-Goog-Visitor-Id"] = cursor.visitor_data
        return headers

    @staticmethod
    def next_body(cursor: SearchCursor) -> bytes:
        """Send the provider's token with its matching anonymous context."""
        client = {
            "clientName": "WEB",
            "clientVersion": cursor.client_version,
            "hl": "en",
        }
        if cursor.visitor_data is not None:
            client["visitorData"] = cursor.visitor_data
        return dumps(
            {"context": {"client": client}, "continuation": cursor.token}
        ).encode()
