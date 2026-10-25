"""Resolve trusted catalogue choices without accepting client media URLs."""

from urllib.parse import urlsplit

from downloader_contracts.search import SearchPlatform, SearchResult
from src.modules.sources.domain.urls import validate_url


def search_download_url(platform: SearchPlatform, result: SearchResult) -> str:
    if platform != SearchPlatform.PINTEREST or not result.id.startswith("e1_"):
        return validate_url(result.webpage_url)
    if len(result.media) != 1:
        # A partial carousel is never presented as a complete download.
        raise ValueError("search_collection_unavailable")
    url = validate_url(result.media[0].url)
    parts = urlsplit(url)
    if parts.path.lower().endswith((".m3u8", ".mpd")):
        raise ValueError("search_unavailable")
    host = (parts.hostname or "").lower()
    if host != "pinimg.com" and not host.endswith(".pinimg.com"):
        raise ValueError("search_unavailable")
    return url
