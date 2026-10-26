import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from downloader_bot.app.live_search import LiveSearch
from downloader_bot.domain.live_search import (
    cursor,
    parse_cursor,
    selection_link,
    term,
)
from downloader_bot.presentation_search import inline_results, platform_picker
from downloader_contracts.search import SearchHit, SearchPlatform, SearchView


def page(query="Daft Punk"):
    return SearchView(
        id=str(uuid4()),
        platform=SearchPlatform.YOUTUBE,
        query=query,
        offset=0,
        results=[
            SearchHit(
                title="<Song>",
                webpage_url="https://youtube.com/watch?v=abc",
                creator="Artist",
            )
        ],
        has_next=True,
    )


def test_inline_terms_pagination_and_selection_links_are_bound():
    request = term("yt Daft Punk")
    assert request.platform == SearchPlatform.YOUTUBE
    assert term("sc Daft Punk").platform == SearchPlatform.SOUNDCLOUD
    assert term("pin cats").platform == SearchPlatform.PINTEREST
    assert term("yt ") is None
    value = page()
    assert parse_cursor(cursor(value, request), request) == (value.id, 5)
    with pytest.raises(ValueError):
        parse_cursor(cursor(value, request), term("yt Another"))
    url = f"https://t.me/test_bot?start=sp_{value.id.replace('-', '')}_0"
    assert selection_link(url, "test_bot") == (value.id, 0)
    for unsafe in [
        url.replace("t.me", "t.me.evil.test"),
        url.replace("test_bot", "other_bot"),
        url + "&extra=1",
    ]:
        with pytest.raises(ValueError):
            selection_link(unsafe, "test_bot")


def test_inline_cards_are_personal_references_without_source_download_urls():
    value = page()
    cards = inline_results(value, "test_bot")
    assert "&lt;Song&gt;" in cards[0].input_message_content.message_text
    assert "sp_" in cards[0].reply_markup.inline_keyboard[0][0].url
    assert (
        "youtube.com/watch" not in cards[0].input_message_content.message_text
    )
    assert all(
        b.switch_inline_query_current_chat is not None
        for row in platform_picker(True).inline_keyboard[:3]
        for b in row
    )
    assert all(
        b.callback_data is not None
        for row in platform_picker(False).inline_keyboard
        for b in row
    )


async def test_typing_coalesces_and_discards_old_results():
    remote = AsyncMock()
    remote.search.return_value = page("latest")
    live = LiveSearch(remote, debounce=0.025)
    first = asyncio.create_task(live.page(123, "1", term("yt old")))
    await asyncio.sleep(0.005)
    last = asyncio.create_task(live.page(123, "2", term("yt latest")))
    old, new = await asyncio.gather(first, last)
    assert old is None and new.query == "latest"
    remote.search.assert_awaited_once()
    assert not live.lanes


async def test_inflight_stale_query_and_cancellation_cleanup():
    started, finish = asyncio.Event(), asyncio.Event()
    remote = AsyncMock()

    async def search(owner, request):
        if request.query == "old":
            started.set()
            await finish.wait()
        return page(request.query)

    remote.search.side_effect = search
    live = LiveSearch(remote, debounce=0)
    old = asyncio.create_task(live.page(123, "1", term("yt old")))
    await started.wait()
    new = asyncio.create_task(live.page(123, "2", term("yt latest")))
    await asyncio.sleep(0.005)
    finish.set()
    first, last = await asyncio.gather(old, new)
    assert first is None and last.query == "latest"
    pending = asyncio.create_task(live.page(123, "3", term("yt latest")))
    pending.cancel()
    with pytest.raises(asyncio.CancelledError):
        await pending
    assert not live.lanes


async def test_inline_answers_are_personal_and_do_not_admit_downloads():
    from types import SimpleNamespace

    from downloader_bot.routers.inline_search import InlineSearchUpdates

    remote = AsyncMock()
    remote.search.return_value = page()
    query = SimpleNamespace(
        id="query-1",
        query="yt Daft Punk",
        offset="",
        from_user=SimpleNamespace(id=123),
        answer=AsyncMock(),
    )
    await InlineSearchUpdates(
        LiveSearch(remote, debounce=0), "test_bot"
    ).query(query)
    answer = query.answer.call_args
    assert answer.kwargs["is_personal"] is True
    assert answer.kwargs["cache_time"] == 1
    assert answer.kwargs["next_offset"]
    assert len(answer.args[0]) == 1
    remote.search_selection.assert_not_awaited()


async def test_inline_capacity_fails_fast_and_releases_after_cancellation():
    from downloader_bot.domain.errors import DownloadRequestFailed

    remote = AsyncMock()
    release = asyncio.Event()
    started = asyncio.Event()
    count = 0

    async def search(owner, request):
        nonlocal count
        count += 1
        if count == 3:
            started.set()
        await release.wait()
        return page()

    remote.search.side_effect = search
    live = LiveSearch(remote, debounce=0)
    tasks = [
        asyncio.create_task(live.page(owner, str(owner), term("yt Daft Punk")))
        for owner in [1, 2, 3]
    ]
    await started.wait()
    with pytest.raises(DownloadRequestFailed, match="search_busy"):
        await live.page(4, "4", term("yt Daft Punk"))
    tasks[0].cancel()
    release.set()
    results = await asyncio.gather(*tasks, return_exceptions=True)
    assert isinstance(results[0], asyncio.CancelledError)
    assert not live.lanes and not live.capacity.locked()


def test_inline_cover_rejects_private_urls():
    from pydantic import ValidationError

    from downloader_contracts.search import SearchCover

    value = page()
    value.results[0].cover_url = "https://i.ytimg.com/vi/abc/hqdefault.jpg"
    assert (
        inline_results(value, "test_bot")[0].thumbnail_url
        == value.results[0].cover_url
    )
    for bad in [
        "http://127.0.0.1/cover.jpg",
        "https://ytimg.com.evil.test/a.jpg",
        "https://user:secret@i.ytimg.com/a.jpg",
    ]:
        with pytest.raises(ValidationError):
            SearchCover(cover_url=bad)


def test_source_cover_selection_keeps_real_artwork_and_omits_unknown_hosts():
    from src.modules.sources.infra.search_child import cover_url, result

    image = "https://i1.sndcdn.com/artworks-real-t500x500.jpg"
    found = result(
        dict(
            id="123",
            title="Song",
            webpage_url="https://soundcloud.com/artist/song",
            thumbnail=image,
        ),
        SearchPlatform.SOUNDCLOUD,
    )
    assert found.cover_url == image
    assert cover_url({"thumbnail": "https://private.test/art.jpg"}) is None
    assert cover_url(
        {"thumbnails": [{"url": "https://i.ytimg.com/vi/abc/hqdefault.jpg"}]}
    )


def test_selected_result_requests_large_cover_without_changing_selection():
    value = page()
    value.results[0].cover_url = "https://i.ytimg.com/vi/abc/hqdefault.jpg"
    card = inline_results(value, "test_bot")[0]
    preview = card.input_message_content.link_preview_options
    assert preview.url == value.results[0].cover_url
    assert preview.prefer_large_media and preview.show_above_text
    assert card.reply_markup.inline_keyboard[0][0].url.endswith("_0")
    value.results[0].cover_url = None
    assert inline_results(value, "test_bot")[
        0
    ].input_message_content.link_preview_options.is_disabled


def test_result_list_keeps_visible_titles_and_all_cover_formats():
    from aiogram.types import InlineQueryResultArticle

    value = page()
    for image in [
        "https://i.ytimg.com/vi/abc/hqdefault.jpg",
        "https://i.ytimg.com/vi_webp/abc/hqdefault.webp",
    ]:
        value.results[0].cover_url = image
        card = inline_results(value, "test_bot")[0]
        assert isinstance(card, InlineQueryResultArticle)
        assert card.title == "<Song>"
        assert card.thumbnail_url == image
        assert "Artist" in card.description
        assert (
            card.input_message_content.link_preview_options.prefer_large_media
        )
        assert card.reply_markup.inline_keyboard[0][0].url.endswith("_0")
