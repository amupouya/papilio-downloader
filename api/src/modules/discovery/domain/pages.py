from downloader_contracts.search import SearchHit, SearchPlatform, SearchView
from src.modules.discovery.domain.models import SearchPageModel

PAGE_SIZE = 5


def view(page: SearchPageModel, offset: int) -> SearchView:
    if (
        offset < 0
        or offset % PAGE_SIZE
        or (offset and offset >= len(page.results))
    ):
        raise ValueError("search_expired")
    previous_id = page.id if offset else page.previous_id
    previous_offset = max(0, offset - PAGE_SIZE)
    return SearchView(
        id=page.id,
        platform=SearchPlatform(page.platform),
        query=page.query,
        offset=offset,
        results=[
            SearchHit.model_validate(row)
            for row in page.results[offset : offset + PAGE_SIZE]
        ],
        has_next=offset + PAGE_SIZE < len(page.results)
        or bool(page.continuation),
        previous_id=previous_id,
        previous_offset=previous_offset,
    )
