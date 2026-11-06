from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from downloader_bot.domain.links import message_links
from downloader_contracts.quality import DownloadProfile
from src.config.settings import Runtime
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import (
    ExtractionRequired,
)
from src.modules.sources.domain.identities import canonical_download_url
from src.modules.sources.domain.platforms import source_platform

VIDEO = "jNQXAC9IVRw"
CANONICAL = "https://www.youtube.com/watch?v=" + VIDEO


@pytest.mark.parametrize(
    "url",
    [
        f"https://m.youtube.com/watch?v={VIDEO}",
        f"https://music.youtube.com/watch?v={VIDEO}&si=share",
        f"https://youtu.be/{VIDEO}?si=share",
        f"https://www.youtube.com/shorts/{VIDEO}?feature=share",
        f"https://m.youtube.com/live/{VIDEO}",
        f"https://www.youtube-nocookie.com/embed/{VIDEO}",
        f"https://www.youtube.com/v/{VIDEO}",
    ],
)
def test_public_video_forms_share_identity(url):
    assert canonical_download_url(url) == CANONICAL
    assert source_platform(url) == "youtube"


def test_aliases_keep_playlist_time_and_opaque_authority():
    url = f"https://m.youtube.com/watch?v={VIDEO}&list=PL123&t=60&index=2"
    assert canonical_download_url(url) == url.replace(
        "m.youtube.com", "www.youtube.com"
    )
    short = f"https://youtu.be/{VIDEO}?t=60&list=PL123"
    assert canonical_download_url(short) == CANONICAL + "&t=60&list=PL123"
    for opaque in [
        f"https://m.youtube.com/watch?v={VIDEO}&token=private",
        f"https://user:secret@m.youtube.com/watch?v={VIDEO}",
        f"https://youtube.com.evil.test/watch?v={VIDEO}",
    ]:
        assert canonical_download_url(opaque) == opaque


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f"m.youtube.com/watch?v={VIDEO}", [CANONICAL.replace("www.", "m.")]),
        (
            f"این رو بگیر (https://youtu.be/{VIDEO})",
            [f"https://youtu.be/{VIDEO}"],
        ),
        ("short.example/path", ["https://short.example/path"]),
        ("short.example", ["https://short.example"]),
        ("short.example?video=123", ["https://short.example?video=123"]),
        ("short.example:443", ["https://short.example:443"]),
        ("short.example/#/watch/123", ["https://short.example/#/watch/123"]),
        ("ویدیو.ایران/تماشا", ["https://ویدیو.ایران/تماشا"]),
        (
            "example.xn--mgba3a4f16a/123",
            ["https://example.xn--mgba3a4f16a/123"],
        ),
        ("HTTP://short.example/123#video", ["HTTP://short.example/123#video"]),
        ("ftp://short.example/123", []),
        ("person@example.com/path", []),
        ("https://[", ["https://["]),
        (
            "https://one.example/a https://two.example/b",
            ["https://one.example/a", "https://two.example/b"],
        ),
    ],
)
def test_message_link_boundary(text, expected):
    assert message_links(text) == expected


def test_telegram_entities_preserve_literal_signed_url_punctuation():
    url = "https://cdn.example/file.mp4?signature=ends.)"
    assert message_links("فایل", [url]) == [url]


async def test_redirected_youtube_reenters_credentials_and_remote_route(
    tmp_path,
):
    direct, extractor, normalizer, sessions, remote = (
        AsyncMock() for _ in range(5)
    )
    direct.download.side_effect = ExtractionRequired(
        "https://m.youtube.com/watch?v=" + VIDEO
    )
    sessions.checkout.return_value = SimpleNamespace(
        cookies="private", id="session"
    )
    remote.download.return_value = SourceFile(100, "video.mp4")
    config = Runtime(
        service_key="x" * 32,
        artifact_root=tmp_path,
        youtube_account="test",
        source_session_key="x" * 32,
        source_engine_socket=tmp_path / "engine.sock",
    )
    sources = SourceTransfers(
        direct, extractor, normalizer, config, sessions, remote
    )
    result = await sources.download(
        "job",
        "token",
        "https://short.example/abc",
        AsyncMock(),
        DownloadProfile.VIDEO_720,
    )
    assert remote.download.await_args.args[2] == CANONICAL
    assert remote.download.await_args.args[4] == "private"
    assert (
        remote.download.await_args.kwargs["profile"]
        == DownloadProfile.VIDEO_720
    )
    sessions.checkout.assert_awaited_once_with("youtube", "test")
    extractor.download.assert_not_awaited()
    normalizer.normalize.assert_not_awaited()
    assert result.public is False
    assert "short.example" not in str(direct.download.side_effect)


async def test_redirect_handoff_cannot_bypass_private_url_validation(tmp_path):
    direct, extractor, normalizer = AsyncMock(), AsyncMock(), AsyncMock()
    direct.download.side_effect = ExtractionRequired(
        "https://private@youtube.com/watch?v=" + VIDEO
    )
    source = SourceTransfers(
        direct,
        extractor,
        normalizer,
        Runtime(service_key="x" * 32, artifact_root=tmp_path),
    )
    with pytest.raises(ValueError, match="unsafe_url"):
        await source.download(
            "job", "token", "https://short.example/abc", AsyncMock()
        )
    extractor.download.assert_not_awaited()


async def test_redirect_routes_known_provider_before_requesting_landing_page():
    from src.modules.sources.infra.direct import validate_redirect

    params = SimpleNamespace(
        url="https://short.example/abc",
        response=SimpleNamespace(headers={"Location": CANONICAL}),
    )
    with pytest.raises(ExtractionRequired) as failure:
        await validate_redirect(None, None, params)
    assert failure.value.resolved_url == CANONICAL
    params.response.headers["Location"] = "http://127.0.0.1/private"
    with pytest.raises(ValueError, match="unsafe_url"):
        await validate_redirect(None, None, params)


async def test_unknown_short_link_extracts_resolved_page_without_sharing():
    direct, extractor, normalizer = AsyncMock(), AsyncMock(), AsyncMock()
    target = "https://video.example/watch/123#player"
    direct.download.side_effect = ExtractionRequired(target)
    extractor.download.return_value = SourceFile(100, "video.mp4", public=True)
    source = SourceTransfers(
        direct, extractor, normalizer, Runtime(service_key="x" * 32)
    )
    progress = AsyncMock(return_value=True)
    file = await source.download(
        "job", "token", "https://short.example/123", progress
    )
    extractor.download.assert_awaited_once_with(
        "job", "token", target, progress
    )
    normalizer.normalize.assert_not_awaited()
    assert not file.public


async def test_unknown_short_link_cannot_extract_private_redirect_target():
    direct, extractor, normalizer = AsyncMock(), AsyncMock(), AsyncMock()
    direct.download.side_effect = ExtractionRequired("http://127.0.0.1/video")
    source = SourceTransfers(
        direct, extractor, normalizer, Runtime(service_key="x" * 32)
    )
    with pytest.raises(ValueError, match="unsafe_url"):
        await source.download(
            "job", "token", "https://short.example/123", AsyncMock()
        )
    extractor.download.assert_not_awaited()


async def test_bot_accepts_mobile_link_without_scheme():
    from aiogram.types import Message

    from downloader_bot.routers.downloads import Updates

    updates = Updates(AsyncMock(), AsyncMock())
    updates.offer = AsyncMock()
    text = "m.youtube.com/watch?v=" + VIDEO
    message = Message.model_validate(
        {
            "message_id": 1,
            "date": 1,
            "chat": {"id": 123, "type": "private"},
            "from": {"id": 123, "is_bot": False, "first_name": "Test"},
            "text": text,
            "entities": [{"type": "url", "offset": 0, "length": len(text)}],
        }
    )
    await updates.link(message, AsyncMock())
    assert updates.offer.await_args.args[2] == "https://" + text


def test_playlist_input_and_raw_signed_url_are_not_reparsed_destructively():
    from downloader_bot.domain.links import playlist_links

    signed = "https://cdn.example/file.mp4?signature=ends.)"
    assert message_links(signed) == [signed]
    assert playlist_links(
        "m.youtube.com/watch?v=" + VIDEO + "\nshort.example:443/path"
    ) == [
        "https://m.youtube.com/watch?v=" + VIDEO,
        "https://short.example:443/path",
    ]
    with pytest.raises(ValueError, match="playlist_links_required"):
        playlist_links("https://one.example/a https://two.example/b")


async def test_search_state_does_not_consume_a_bare_mobile_download_link():
    from aiogram import Bot, Dispatcher
    from aiogram.types import Update

    from downloader_bot.routers.downloads import Updates
    from downloader_bot.routers.search import SearchState, SearchUpdates
    from tests.integration.test_inline_search import TelegramSearchSession

    remote, offer = AsyncMock(), AsyncMock()
    downloads = Updates(remote, AsyncMock())
    downloads.offer = offer
    dispatcher = Dispatcher()
    dispatcher.include_router(SearchUpdates(remote, offer).router)
    dispatcher.include_router(downloads.router)
    bot = Bot("42:test", session=TelegramSearchSession())
    state = dispatcher.fsm.get_context(bot=bot, chat_id=123, user_id=123)
    await state.set_state(SearchState.query)
    await state.update_data(search_platform="youtube")
    try:
        await dispatcher.feed_update(
            bot,
            Update.model_validate(
                {
                    "update_id": 1,
                    "message": {
                        "message_id": 1,
                        "date": 1,
                        "chat": {"id": 123, "type": "private"},
                        "from": {
                            "id": 123,
                            "is_bot": False,
                            "first_name": "Test",
                        },
                        "text": "m.youtube.com/watch?v=" + VIDEO,
                    },
                }
            ),
        )
        assert (
            offer.await_args.args[2]
            == "https://m.youtube.com/watch?v=" + VIDEO
        )
        remote.search.assert_not_awaited()
    finally:
        await dispatcher.storage.close()
        await bot.session.close()
