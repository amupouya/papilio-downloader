import io
import json
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from src.config.settings import Runtime
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.platforms import PLATFORMS, source_platform
from src.modules.sources.infra.extract_child import download_image
from src.modules.sources.infra.images import original_image
from src.modules.sources.infra.pinterest import pinterest
from src.modules.sources.infra.radiojavan import radiojavan
from src.modules.sources.infra.twitter import twitter


@pytest.mark.parametrize(
    ("platform", "host"),
    [
        (platform, host)
        for platform, hosts in PLATFORMS.items()
        for host in hosts
    ],
)
async def test_every_source_uses_bounded_extraction(platform, host, tmp_path):
    direct, engine, normalizer = AsyncMock(), AsyncMock(), AsyncMock()
    engine.download.return_value = SourceFile(100, "complete.mp4")
    transfers = SourceTransfers(
        direct,
        engine,
        normalizer,
        Runtime(service_key="x" * 32, artifact_root=tmp_path),
    )
    url = "https://www." + host + "/public"
    assert source_platform(url) == platform
    await transfers.download(str(uuid4()), str(uuid4()), url, AsyncMock())
    engine.download.assert_awaited_once()
    direct.download.assert_not_awaited()
    normalizer.normalize.assert_not_awaited()
    assert (
        source_platform("https://" + host + ".attacker.example/public") is None
    )


class Response(io.BytesIO):
    def __init__(self, body, url, length=None):
        super().__init__(body)
        self.url = url
        self.headers = (
            {} if length is None else {"Content-Length": str(length)}
        )


class Client:
    def __init__(
        self, body, url="https://play.radiojavan.com/playlist/sample"
    ):
        self.body, self.url = body, url

    def urlopen(self, request):
        return Response(self.body, self.url)


def test_radiojavan_requires_complete_catalogue_and_real_audio_links():
    url = "https://play.radiojavan.com/playlist/sample"
    rows = [
        {"id": str(i), "song": title, "link": "https://media.example/song.mp3"}
        for i, title in enumerate(["Second", "First", "Second"])
    ]
    result = radiojavan(
        Client(json.dumps({"mp3s": rows, "count": 3}).encode()), url
    )
    assert result is not None
    assert [entry["title"] for entry in result["entries"]] == [
        "Second",
        "First",
        "Second",
    ]
    for payload in ({"mp3s": rows, "count": 4}, {"mp3s": rows}):
        with pytest.raises(ValueError, match="incomplete_catalogue"):
            radiojavan(Client(json.dumps(payload).encode()), url)
    rows[0]["link"] = "http://127.0.0.1/private.mp3"
    with pytest.raises(ValueError, match="unsafe_url"):
        radiojavan(
            Client(json.dumps({"mp3s": rows, "count": 3}).encode()), url
        )


def test_image_download_rejects_oversize_truncation_and_html(tmp_path):
    entry = original_image(
        "https://i.pinimg.com/originals/photo.jpg", "Photo", "1"
    )
    progress = type("Progress", (), {"hook": lambda *args: None})()
    for index, (body, length, limit, error) in enumerate(
        [
            (b"\xff\xd8\xff" + b"x" * 30, None, 10, "too_large"),
            (b"\xff\xd8\xff", 100, 200, "incomplete_file"),
            (b"<html>login</html>", None, 100, "incomplete_file"),
        ]
    ):
        client = type(
            "ImageClient",
            (),
            {"urlopen": lambda self, url: Response(body, url, length)},
        )()
        with pytest.raises(ValueError, match=error):
            download_image(
                client, entry, tmp_path / f"{index}.jpg", limit, progress
            )


def test_image_url_cannot_select_an_arbitrary_file():
    with pytest.raises(ValueError, match="unsupported_source"):
        original_image("https://i.pinimg.com/document.html", "Image", "1")
    with pytest.raises(ValueError, match="unsafe_url"):
        original_image("http://127.0.0.1/photo.jpg", "Image", "1")


def test_pinterest_downloads_original_and_never_a_video_thumbnail(monkeypatch):
    from yt_dlp.extractor.pinterest import PinterestIE

    data = {
        "id": "123",
        "title": "Original",
        "images": {
            "orig": {"url": "https://i.pinimg.com/originals/real.jpg"},
            "236x": {"url": "https://i.pinimg.com/236x/thumbnail.jpg"},
        },
    }
    monkeypatch.setattr(PinterestIE, "_call_api", lambda *args: {"data": data})
    monkeypatch.setattr(
        PinterestIE, "_extract_video", lambda *args: {"formats": []}
    )
    result = pinterest(Client(b""), "https://www.pinterest.com/pin/123/")
    assert result["url"].endswith("originals/real.jpg")
    for field, value, error in (
        ("videos", {"video_list": {}}, "source_unavailable"),
        ("is_video", True, "source_unavailable"),
        ("carousel_data", {"carousel_slots": [{}, {}]}, "unsupported_source"),
        ("story_pin_data", {"pages": [{}, {}]}, "unsupported_source"),
    ):
        data[field] = value
        with pytest.raises(ValueError, match=error):
            pinterest(Client(b""), "https://www.pinterest.com/pin/123/")
        del data[field]
    del data["images"]["orig"]
    with pytest.raises(ValueError, match="source_unavailable"):
        pinterest(Client(b""), "https://www.pinterest.com/pin/123/")


def test_twitter_mixed_post_retains_original_order_and_selected_photo(
    monkeypatch,
):
    from yt_dlp.extractor.twitter import TwitterIE

    status = {
        "full_text": "Mixed post",
        "favorite_count": 0,
        "reply_count": 12,
        "retweet_count": 4,
        "user": {"name": "Creator", "screen_name": "creator"},
        "extended_entities": {
            "media": [
                {
                    "type": "photo",
                    "media_url_https": "https://pbs.twimg.com/media/a.jpg",
                },
                {
                    "type": "video",
                    "id_str": "2",
                    "video_info": {
                        "duration_millis": 4000,
                        "variants": [
                            {"url": "https://video.twimg.com/movie.mp4"}
                        ],
                    },
                },
                {
                    "type": "photo",
                    "media_url_https": "https://pbs.twimg.com/media/c.png",
                },
            ]
        },
    }
    monkeypatch.setattr(TwitterIE, "_extract_status", lambda *args: status)
    monkeypatch.setattr(
        TwitterIE,
        "_extract_variant_formats",
        lambda *args: (
            [{"url": "https://video.twimg.com/movie.mp4", "ext": "mp4"}],
            {},
        ),
    )
    result = twitter(Client(b""), "https://x.com/example/status/123")
    assert result is not None
    assert [e.get("papilio_image", False) for e in result["entries"]] == [
        True,
        False,
        True,
    ]
    assert result["like_count"] == 0 and result["comment_count"] == 12
    assert result["description"] == "Mixed post"
    assert result["uploader"] == "Creator"
    assert result["entries"][0]["url"].endswith("name=orig&format=jpg")
    result = twitter(Client(b""), "https://x.com/example/status/123/photo/3")
    assert result is not None and len(result["entries"]) == 1
    assert "/c.png?" in result["entries"][0]["url"]
