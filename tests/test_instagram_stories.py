import json
from io import BytesIO

import pytest

from src.modules.sources.infra.instagram import (
    InstagramStoryMediaIE,
    instagram,
)

STORIES = "https://www.instagram.com/stories/example/"
REELS = [
    dict(
        id="123",
        is_video=True,
        video_url="video-token",
        display_url="cover-token",
        taken_at=1700000000,
    ),
    dict(
        id="456",
        is_video=False,
        video_url="",
        display_url="photo-token",
        display_url_filename="original.jpg",
        taken_at=1700000001,
    ),
]


class Client:
    def __init__(self, reels=REELS, username="example", private=False):
        event = [
            "searchResult",
            {
                "data": dict(
                    status="success",
                    serverType="stories",
                    username=username,
                    user=dict(
                        username=username, is_private=private, reels=reels
                    ),
                )
            },
        ]
        self.responses = [
            json.dumps({"token": "ephemeral"}),
            "0" + json.dumps({"sid": "session", "pingInterval": 25000}),
            "ok",
            "40" + json.dumps({"sid": "socket"}),
            "ok",
            "42" + json.dumps(event),
            "ok",
        ]
        self.requests = []
        self.params = {}

    def urlopen(self, request):
        self.requests.append(request)
        return BytesIO(self.responses.pop(0).encode())


@pytest.fixture(autouse=True)
def native_requires_login(monkeypatch):
    def login(self, url):
        raise ValueError("login_required")

    monkeypatch.setattr(InstagramStoryMediaIE, "extract", login)


def test_story_link_selects_exact_original_video():
    client = Client()
    result = instagram(client, STORIES + "123/")
    assert result["id"] == "123"
    assert result["url"].endswith("video-token")
    assert (
        result["http_headers"]["Referer"]
        == "https://insta-stories-viewer.com/"
    )
    assert not result.get("papilio_image")


def test_story_profile_retains_photo_and_video_order():
    result = instagram(Client(), STORIES)
    assert [x["id"] for x in result["entries"]] == ["123", "456"]
    assert result["entries"][1]["papilio_image"]
    assert result["entries"][1]["url"].endswith("photo-token")
    assert result["entries"][1]["ext"] == "jpg"


@pytest.mark.parametrize(
    "client,url",
    [
        (Client(), STORIES + "999/"),
        (Client(username="another"), STORIES),
        (Client(private=True), STORIES),
        (Client(reels=[{**REELS[0], "video_url": ""}]), STORIES),
        (Client(reels=REELS + REELS), STORIES),
        (Client(reels=[]), STORIES),
    ],
)
def test_missing_or_mismatched_story_never_delivers_other_media(client, url):
    with pytest.raises(ValueError):
        instagram(client, url)


def test_security_failure_never_tries_public_viewer(monkeypatch):
    def unsafe(self, url):
        raise ValueError("unsafe_url")

    monkeypatch.setattr(InstagramStoryMediaIE, "extract", unsafe)
    client = Client()
    with pytest.raises(ValueError, match="unsafe_url"):
        instagram(client, STORIES + "123/")
    assert not client.requests


def test_highlight_failure_is_not_replaced_by_incomplete_public_snapshot():
    client = Client()
    with pytest.raises(ValueError, match="login_required"):
        instagram(
            client,
            "https://www.instagram.com/stories/highlights/18122391400892549/",
        )
    assert not client.requests


def test_public_viewer_heartbeat_without_result_is_bounded():
    from src.modules.sources.infra.instagram_stories import StoryCatalogue

    client = Client()
    client.responses = ["2", "ok"] * 6
    with pytest.raises(ValueError, match="source_unavailable"):
        StoryCatalogue(client).receive("/socket.io/?EIO=4&transport=polling")
    assert len(client.requests) == 12
    assert all(
        0 < request.extensions["timeout"] <= 8 for request in client.requests
    )


def test_public_viewer_deadline_stops_before_another_network_call():
    from src.modules.sources.infra.instagram_stories import StoryCatalogue

    client = Client()
    catalogue = StoryCatalogue(client)
    catalogue.deadline = 0
    with pytest.raises(ValueError, match="source_unavailable"):
        catalogue.request("/connect/")
    assert not client.requests


def test_specific_story_does_not_require_an_unrelated_story_file():
    client = Client(reels=[REELS[0], {**REELS[1], "display_url": ""}])
    result = instagram(client, STORIES + "123/")
    assert result["id"] == "123"
