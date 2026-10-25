import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.modules.sources.infra.tiktok import tiktok


def response(play="https://cdn.example.com/video.mp4"):
    return {
        "code": 0,
        "data": {
            "id": "123",
            "play": play,
            "size": 1000,
            "duration": 41,
            "title": "Public video",
            "digg_count": 8,
            "comment_count": 3,
            "author": {"nickname": "Creator"},
        },
    }


def test_short_tiktok_resolution_keeps_a_real_video_and_public_metadata():
    downloader = SimpleNamespace(
        urlopen=Mock(return_value=BytesIO(json.dumps(response()).encode()))
    )
    result = tiktok(
        downloader,
        "https://vt.tiktok.com/ZS48Un7Ug/",
        "https://resolver.example.com/api/",
    )
    assert result["formats"][0]["url"] == "https://cdn.example.com/video.mp4"
    assert result["duration"] == 41 and result["like_count"] == 8
    assert result["uploader"] == "Creator"


def test_resolver_must_not_turn_a_private_destination_into_a_download():
    downloader = SimpleNamespace(
        urlopen=Mock(
            return_value=BytesIO(
                json.dumps(response("http://127.0.0.1/secret.mp4")).encode()
            )
        )
    )
    with pytest.raises(ValueError, match="unsafe_url"):
        tiktok(
            downloader,
            "https://vm.tiktok.com/example/",
            "https://resolver.example.com/api/",
        )


def test_resolver_does_not_substitute_images_or_failed_responses():
    for payload in [{"code": -1}, {"code": 0, "data": {"images": [{}]}}]:
        with pytest.raises(ValueError, match="source_unavailable"):
            tiktok(
                SimpleNamespace(
                    urlopen=Mock(
                        return_value=BytesIO(json.dumps(payload).encode())
                    )
                ),
                "https://vt.tiktok.com/example/",
                "https://resolver.example.com/api/",
            )
