import io
from unittest.mock import Mock

import pytest
from yt_dlp import YoutubeDL
from yt_dlp.extractor.pinterest import PinterestIE

from src.modules.sources.infra.pinterest import pinterest

PIN = "1145321749009971029"
VIDEO = "https://v1.pinimg.com/videos/mc/720p/original.mp4"


class Redirect(io.BytesIO):
    def __init__(self, url):
        super().__init__(b"")
        self.url = url


@pytest.mark.parametrize(
    "path",
    [f"/pin/{PIN}/", f"/pin/{PIN}/sent/", f"/pin/hairstyle--{PIN}/sent/"],
)
@pytest.mark.parametrize("short", [False, True])
def test_shared_pin_preserves_identity_and_downloads_video(
    monkeypatch, path, short
):
    canonical = "https://www.pinterest.com" + path
    data = {
        "id": PIN,
        "title": "Hairstyle",
        "videos": {
            "video_list": {
                "V_720P": {"url": VIDEO, "duration": 12000, "height": 720}
            }
        },
        "images": {
            "orig": {"url": "https://i.pinimg.com/originals/cover.jpg"}
        },
    }
    api = Mock(return_value={"data": data})
    monkeypatch.setattr(PinterestIE, "_call_api", api)
    with YoutubeDL({"quiet": True}) as client:
        redirect = Mock(return_value=Redirect(canonical))
        monkeypatch.setattr(client, "urlopen", redirect)
        result = pinterest(
            client, "https://pin.it/7ioX551rL" if short else canonical
        )
    assert result["id"] == PIN
    assert result["formats"][0]["url"] == VIDEO
    assert result["duration"] == 12
    assert not result.get("papilio_image")
    api.assert_called_once_with(
        "Pin", PIN, {"field_set_key": "unauth_react_main_pin", "id": PIN}
    )
    assert redirect.call_count == int(short)


@pytest.mark.parametrize(
    ("target", "error"),
    [
        (f"http://127.0.0.1/pin/{PIN}/sent/", "unsafe_url"),
        (
            f"https://pinterest.com.attacker.example/pin/{PIN}/",
            "unsupported_source",
        ),
        (f"https://example.com/pin/{PIN}/sent/", "unsupported_source"),
        ("https://www.pinterest.com/board/example/", "unsupported_source"),
        (
            f"https://www.pinterest.com/pin/{PIN}/sent/extra",
            "unsupported_source",
        ),
    ],
)
def test_short_pin_rejects_unrelated_or_unsafe_destinations(
    monkeypatch, target, error
):
    api = Mock()
    monkeypatch.setattr(PinterestIE, "_call_api", api)
    with YoutubeDL({"quiet": True}) as client:
        monkeypatch.setattr(client, "urlopen", lambda url: Redirect(target))
        with pytest.raises(ValueError, match=error):
            pinterest(client, "https://pin.it/7ioX551rL")
    api.assert_not_called()
