import re
from collections.abc import Iterator
from urllib.parse import unquote

from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.domain.models.addresses import LinkAddress
from src.apps.core.downloader.links.infra.routes.spotify import (
    SpotifyLinkParser,
)
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.network import PublicURL, check_public_ip


class URLParser:
    _MAX_URL = 8192

    def __init__(self, urls: PublicURL, hosts: frozenset[str]) -> None:
        self.urls = urls
        self.hosts = hosts

    def parse(self, url: str) -> LinkAddress:
        value = url.strip()
        if not value or len(value) > self._MAX_URL:
            raise LinkError("invalid_url")
        if spotify := SpotifyLinkParser.uri_parts(value):
            value = f"https://open.spotify.com/{spotify[0]}/{spotify[1]}"
        elif "://" not in value:
            value = value.removeprefix("//")
            host = value.partition("/")[0].lower().removeprefix("www.")
            if host in self.hosts:
                value = f"https://{value}"
        try:
            parsed = self.urls.parse(value)
            hostname = parsed.raw_host
            if hostname is None:
                raise LinkError("invalid_url")
            host = hostname.lower().rstrip(".")
            if host == "localhost" or host.endswith((".localhost", ".local")):
                raise LinkError("unsafe_destination")
            check_public_ip(host)
            # Split before decoding so escaped separators cannot create routes.
            parts = (
                tuple(
                    unquote(part)
                    for part in parsed.raw_path.strip("/").split("/")
                )
                if parsed.raw_path.strip("/")
                else ()
            )
            return LinkAddress(
                str(parsed),
                host.removeprefix("www."),
                parts,
                tuple(parsed.query.items()),
            )
        except PublicHTTPError as error:
            raise LinkError(error.code.value) from None


class TextLinkParser:
    _MAX_TEXT = 64 * 1024
    _MAX_LINKS = 100
    _LINK_CHAR = (
        r'[^\s<>"«»“”‘’〈〉【】،؛؟'
        r"\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069]"
    )

    def __init__(self, hosts: frozenset[str]) -> None:
        self.hosts = hosts
        domains = "|".join(re.escape(host) for host in sorted(hosts))
        self.pattern = re.compile(
            rf"(?<![\w@./])(?:https?://{self._LINK_CHAR}+"
            rf"|(?://)?(?:www\.)?(?:{domains})/{self._LINK_CHAR}*"
            rf"|{SpotifyLinkParser.URI_PATTERN}(?!\w))",
            re.IGNORECASE,
        )

    def extract(self, text: str) -> Iterator[tuple[int, str]]:
        if len(text) > self._MAX_TEXT:
            raise LinkError("link_text_too_large")
        for index, match in enumerate(self.pattern.finditer(text)):
            if index >= self._MAX_LINKS:
                raise LinkError("too_many_links")
            value = match[0]
            authority = value.split("://", 1)[-1].lstrip("/").partition("/")[0]
            if authority.lower().removeprefix("www.") in self.hosts:
                value = value.rstrip(".,;!")
            for opening, closing in (("(", ")"), ("[", "]"), ("{", "}")):
                while value.endswith(closing) and (
                    value.count(closing) > value.count(opening)
                ):
                    value = value[:-1]
            yield match.start(), value
