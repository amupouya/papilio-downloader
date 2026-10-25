"""Bounded typeahead coordination; no extractor or database access."""

import asyncio
from dataclasses import dataclass, field

from downloader_bot.app.search import ISearchRequests
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.live_search import parse_cursor
from downloader_contracts.search import SearchQuery, SearchView


@dataclass
class Lane:
    latest: str = ""
    users: int = 0
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class LiveSearch:
    def __init__(self, requests: ISearchRequests, debounce: float = 0.6):
        self.requests, self.debounce = requests, debounce
        self.lanes: dict[int, Lane] = {}
        self.capacity = asyncio.Semaphore(3)

    async def page(
        self, owner: int, token: str, query: SearchQuery, offset: str = ""
    ) -> SearchView | None:
        if owner not in self.lanes and len(self.lanes) >= 64:
            raise DownloadRequestFailed("search_busy")
        lane = self.lanes.setdefault(owner, Lane())
        lane.latest, lane.users = token, lane.users + 1
        try:
            await asyncio.sleep(self.debounce)
            if lane.latest != token:
                return None
            async with lane.lock:
                if lane.latest != token:
                    return None
                if self.capacity.locked():
                    raise DownloadRequestFailed("search_busy")
                async with self.capacity:
                    if offset:
                        id, position = parse_cursor(offset, query)
                        page = await self.requests.search_page(
                            owner, id, position
                        )
                    else:
                        page = await self.requests.search(owner, query)
                if lane.latest != token:
                    return None
                if (
                    page.platform != query.platform
                    or page.query.casefold() != query.query.casefold()
                ):
                    raise DownloadRequestFailed("search_expired")
                return page
        finally:
            lane.users -= 1
            if lane.users == 0:
                self.lanes.pop(owner, None)
