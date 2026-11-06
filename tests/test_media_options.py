import pytest

from downloader_contracts.quality import DownloadProfile
from src.modules.sources.domain.profiles import media_options


@pytest.mark.parametrize(
    "url",
    [
        "https://open.spotify.com/track/abc",
        "https://open.spotify.com/album/abc",
        "https://open.spotify.com/playlist/abc",
        "https://spotify.link/abc",
        "https://on.soundcloud.com/abc",
        "https://soundcloud.com/artist/sets/album",
        "https://example.com/song.MP3?download=1",
        "https://example.com/song.m4a",
        "https://www.radiojavan.com/mp3s/mp3/song",
        "https://www.radiojavan.com/playlist/mp3/list",
    ],
)
def test_audio_inputs_never_offer_video(url):
    options = media_options(url)
    assert options.kind == "audio"
    assert options.recommended == DownloadProfile.AUDIO_192
    assert {p.value for p in options.profiles} == {
        "auto",
        "a128",
        "a192",
        "a320",
    }


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abc",
        "https://www.radiojavan.com/videos/video/abc",
        "https://example.com/movie.mp4",
    ],
)
def test_video_still_offers_audio_and_video(url):
    options = media_options(url)
    assert options.kind == "video"
    assert set(options.profiles) == set(DownloadProfile)


def test_photo_and_unknown_are_not_misrepresented_as_music():
    assert media_options("https://example.com/photo.jpg").profiles == [
        DownloadProfile.AUTO
    ]
    assert (
        media_options("https://soundcloud.com.evil.test/a").kind == "unknown"
    )
    assert media_options("https://rj.app/abc").kind == "unknown"
    with pytest.raises(ValueError):
        media_options("http://127.0.0.1/private.mp3")


@pytest.mark.parametrize(
    "url",
    [
        "https://unknown.example/watch/123",
        "https://short.example/abc",
        "https://unknown.example/#/video/123",
        "https://cdn.example/video.m3u8?signature=opaque",
        "https://cdn.example/video.mpd",
    ],
)
def test_unknown_pages_short_links_and_manifests_offer_a_download_attempt(url):
    from downloader_contracts.quality import DownloadProfile

    assert media_options(url).profiles == list(DownloadProfile)


async def test_options_cross_real_authenticated_http_and_bot_adapter():
    import httpx
    from dishka import Provider, Scope, make_async_container
    from dishka.integrations.fastapi import setup_dishka
    from fastapi import FastAPI
    from pydantic import SecretStr

    from downloader_bot.config.settings import BotSettings
    from downloader_bot.infra.backend import Backend
    from src.config.settings import Runtime
    from src.modules.sources.routers.http import router

    runtime = Runtime(service_key="x" * 32)
    provider = Provider(scope=Scope.APP)
    provider.provide(lambda: runtime, provides=Runtime)
    container = make_async_container(provider)
    app = FastAPI()
    app.include_router(router)
    setup_dishka(container, app)
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            denied = await client.post(
                "/internal/sources/media-options",
                json={"url": "https://open.spotify.com/track/abc"},
            )
            assert denied.status_code == 401
            backend = Backend(
                client,
                BotSettings(
                    token=SecretStr("test-only"),
                    service_key=SecretStr("x" * 32),
                    backend_url="http://test",
                ),
            )
            options = await backend.media_options(
                "https://open.spotify.com/track/abc"
            )
            assert options.kind == "audio"
            assert DownloadProfile.VIDEO_720 not in options.profiles
    finally:
        await container.close()
