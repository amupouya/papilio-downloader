"""Public discovery input, immutable cards and source reference boundaries."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from downloader_bot.presentation_search import results_card
from downloader_contracts.search import (
    SearchMedia,
    SearchPlatform,
    SearchQuery,
    SearchResult,
)
from src.modules.discovery.domain.models import SearchPageModel
from src.modules.discovery.domain.pages import view
from src.modules.sources.domain.search import search_download_url


def test_query_is_bounded_and_only_ready_platforms_are_accepted():
    assert (
        SearchQuery(platform="youtube", query="  Daft   Punk ").query
        == "Daft Punk"
    )
    for platform in ["spotify", "tiktok", "other"]:
        with pytest.raises(ValidationError):
            SearchQuery(platform=platform, query="hello")
    with pytest.raises(ValidationError):
        SearchQuery(platform="youtube", query="x" * 201)
    with pytest.raises(ValidationError):
        SearchQuery(
            platform="youtube",
            query="hi",
            continuation={"url": "http://127.0.0.1"},
        )


def test_page_preserves_order_escapes_metadata_and_hides_private_cursor():
    now = datetime.now(timezone.utc)
    page = SearchPageModel(
        id=str(uuid4()),
        owner_id=123,
        platform="youtube",
        query="<topic>",
        query_key="x" * 64,
        created_at=now,
        expires_at=now,
        results=[
            SearchResult(
                id=str(i),
                title=f"<Title {i}>",
                creator="<Artist>",
                webpage_url=f"https://www.youtube.com/watch?v=abcdefghij{i}",
            ).model_dump()
            for i in range(12)
        ],
        continuation={"visitor": "private-engine-token"},
    )
    first = view(page, 0)
    second = view(page, 5)
    text, markup = results_card(second)
    assert first.results[0].title == "<Title 0>"
    assert second.results[0].title == "<Title 5>"
    assert "&lt;Title 5&gt;" in text and "<Title 5>" not in text
    assert "private-engine-token" not in first.model_dump_json()
    assert second.previous_id == page.id and second.previous_offset == 0
    assert all(
        len((button.callback_data or "").encode()) <= 64
        for row in markup.inline_keyboard
        for button in row
    )
    for offset in [1, -1, 15]:
        with pytest.raises(ValueError):
            view(page, offset)


def test_pinterest_never_turns_an_incomplete_carousel_into_a_single_file():
    pin = SearchResult(
        id="e1_pin",
        title="Pin",
        webpage_url="https://www.pinterest.com/pin/e1_pin/",
        media=[
            SearchMedia(
                url="https://i.pinimg.com/originals/photo.jpg", kind="image"
            )
        ],
    )
    assert (
        search_download_url(SearchPlatform.PINTEREST, pin) == pin.media[0].url
    )
    pin.media.append(
        SearchMedia(
            url="https://i.pinimg.com/originals/second.jpg", kind="image"
        )
    )
    with pytest.raises(ValueError, match="search_collection_unavailable"):
        search_download_url(SearchPlatform.PINTEREST, pin)
    pin.media = [SearchMedia(url="https://evil.test/photo.jpg", kind="image")]
    with pytest.raises(ValueError, match="search_unavailable"):
        search_download_url(SearchPlatform.PINTEREST, pin)


def test_pinterest_hls_uses_the_real_mp4_and_never_a_playlist_document():
    from src.modules.sources.infra.search_child import pinterest_media

    hls = "https://v1.pinimg.com/videos/hls/example.m3u8"
    mp4 = "https://v1.pinimg.com/videos/720p/example.mp4"
    media = pinterest_media({"url": hls, "_fallback": [mp4]})
    assert media.url == mp4 and media.kind == "video"
    pin = SearchResult(
        id="e1_video",
        title="Video",
        webpage_url="https://www.pinterest.com/pin/e1_video/",
        media=[media],
    )
    assert search_download_url(SearchPlatform.PINTEREST, pin) == mp4
    pin.media = [pinterest_media({"url": hls})]
    assert pin.media[0].kind == "video"
    with pytest.raises(ValueError, match="search_unavailable"):
        search_download_url(SearchPlatform.PINTEREST, pin)
