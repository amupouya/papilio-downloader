from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import UUID, uuid4

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.search import (
    SearchPlatform,
    SearchQuery,
    SearchResult,
    SearchSelection,
    SearchView,
    SourceSearchPage,
    SourceSearchRequest,
)
from src.modules.discovery.domain.models import SearchPageModel
from src.modules.discovery.domain.pages import PAGE_SIZE, view
from src.modules.discovery.interfaces import SearchPages
from src.modules.sources.interfaces import IPlatformSearch
from src.modules.sources.public import search_download_url


class Discovery:
    def __init__(self, pages: SearchPages, source: IPlatformSearch):
        self.pages, self.source = pages, source

    async def start(self, owner: int, query: SearchQuery) -> SearchView:
        key = sha256(
            (
                "search.v5:" + query.platform + ":" + query.query.casefold()
            ).encode()
        ).hexdigest()
        cached = await self.cached(owner, key)
        if cached is None:
            results = await self.source.page(
                SourceSearchRequest(**query.model_dump())
            )
            cached = await self.store(owner, key, query, results)
        return view(cached, 0)

    async def page(self, owner: int, id: str, offset: int) -> SearchView:
        page = await self.get(owner, id)
        if offset == -1:
            offset = (
                ((len(page.results) - 1) // PAGE_SIZE) * PAGE_SIZE
                if page.results
                else 0
            )
        if offset == len(page.results) or (
            offset > len(page.results) and offset % PAGE_SIZE == 0
        ):
            if (
                offset
                != ((len(page.results) + PAGE_SIZE - 1) // PAGE_SIZE)
                * PAGE_SIZE
                or not page.continuation
            ):
                raise ValueError("search_expired")
            child = await self.successor(owner, page.id)
            if child is None:
                response = await self.source.page(
                    SourceSearchRequest(
                        platform=SearchPlatform(page.platform),
                        query=page.query,
                        continuation=page.continuation,
                    )
                )
                child = await self.store(
                    owner,
                    page.query_key,
                    SearchQuery(
                        platform=SearchPlatform(page.platform),
                        query=page.query,
                    ),
                    response,
                    page,
                )
            page, offset = child, 0
        result = view(page, offset)
        if offset == 0 and page.previous_id:
            result.previous_offset = -1
        return result

    @transactional
    async def cached(self, owner: int, key: str) -> SearchPageModel | None:
        result = await self.pages.cached(
            owner, key, datetime.now(timezone.utc) - timedelta(minutes=5)
        )
        return result

    @transactional
    async def get(self, owner: int, id: str) -> SearchPageModel:
        page = await self.pages.get(
            owner, str(UUID(id)), datetime.now(timezone.utc)
        )
        if page is None:
            raise ValueError("search_expired")
        return page

    @transactional
    async def successor(self, owner: int, id: str) -> SearchPageModel | None:
        page = await self.pages.child(owner, id)
        return page

    @transactional
    async def store(
        self,
        owner: int,
        key: str,
        query: SearchQuery,
        source: SourceSearchPage,
        previous: SearchPageModel | None = None,
    ) -> SearchPageModel:
        now = datetime.now(timezone.utc)
        page = SearchPageModel(
            id=str(uuid4()),
            owner_id=owner,
            query_key=key,
            platform=query.platform,
            query=query.query,
            previous_id=previous.id if previous else None,
            results=[row.model_dump() for row in source.results],
            continuation=source.continuation,
            created_at=now,
            expires_at=previous.expires_at
            if previous
            else now + timedelta(minutes=15),
        )
        await self.pages.prune(now - timedelta(hours=1))
        saved = await self.pages.save(page)
        return saved

    async def select(self, owner: int, id: str, index: int) -> SearchSelection:
        page = await self.get(owner, id)
        if index < 0 or index >= len(page.results):
            raise ValueError("search_expired")
        row = SearchResult.model_validate(page.results[index])
        if row.download_restricted:
            raise ValueError("search_media_restricted")
        url = search_download_url(SearchPlatform(page.platform), row)
        return SearchSelection(
            url=url, webpage_url=row.webpage_url, title=row.title
        )
