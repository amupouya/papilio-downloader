"""Inline terms and owner-checked references; source cursors stay private."""

from hashlib import sha256
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

from downloader_contracts.search import SearchPlatform, SearchQuery, SearchView

PREFIXES = {
    "yt": SearchPlatform.YOUTUBE,
    "sc": SearchPlatform.SOUNDCLOUD,
    "pin": SearchPlatform.PINTEREST,
}


def term(text: str) -> SearchQuery | None:
    head, _, tail = text.strip().partition(" ")
    platform = PREFIXES.get(head.lower(), SearchPlatform.YOUTUBE)
    query = tail if head.lower() in PREFIXES else text
    if len(query.strip()) < 2:
        return None
    return SearchQuery(platform=platform, query=query)


def fingerprint(query: SearchQuery) -> str:
    return sha256(
        (query.platform + ":" + query.query.casefold()).encode()
    ).hexdigest()[:12]


def cursor(page: SearchView, query: SearchQuery) -> str:
    if not page.has_next:
        return ""
    offset = page.offset + 5 if page.results else page.offset
    return f"{UUID(page.id).hex}:{offset}:{fingerprint(query)}"


def parse_cursor(value: str, query: SearchQuery) -> tuple[str, int]:
    id, offset, key = value.split(":")
    if (
        key != fingerprint(query)
        or not offset.isdigit()
        or not 0 <= int(offset) <= 200
    ):
        raise ValueError("search_expired")
    return str(UUID(id)), int(offset)


def selection(value: str) -> tuple[str, int]:
    prefix, id, index = value.split("_")
    if prefix != "sp" or not index.isdigit() or not 0 <= int(index) < 200:
        raise ValueError("search_expired")
    return str(UUID(id)), int(index)


def selection_link(url: str, username: str) -> tuple[str, int]:
    parts = urlsplit(url)
    values = parse_qs(parts.query)
    if (
        parts.scheme != "https"
        or parts.netloc != "t.me"
        or parts.path.lower() != "/" + username.lower()
        or set(values) != {"start"}
        or len(values["start"]) != 1
        or parts.fragment
    ):
        raise ValueError("search_expired")
    return selection(values["start"][0])
