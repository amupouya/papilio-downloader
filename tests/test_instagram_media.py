import pytest

from src.modules.sources.infra.instagram import InstagramMediaIE


def image(id):
    return {
        "pk": id,
        "media_type": 1,
        "image_versions2": {
            "candidates": [
                {
                    "url": "https://cdninstagram.com/small.jpg",
                    "width": 100,
                    "height": 100,
                },
                {
                    "url": "https://cdninstagram.com/original.jpg",
                    "width": 1080,
                    "height": 1350,
                },
            ]
        },
    }


def test_photo_uses_largest_delivered_version():
    result = InstagramMediaIE()._extract_product_media(image(1))
    assert result["papilio_image"]
    assert result["url"].endswith("original.jpg")


def test_mixed_carousel_preserves_every_member_and_order():
    video = {
        "pk": 2,
        "media_type": 2,
        "video_versions": [
            {
                "url": "https://cdninstagram.com/movie.mp4",
                "width": 480,
                "height": 480,
            },
        ],
        "image_versions2": image(2)["image_versions2"],
    }
    result = InstagramMediaIE()._extract_product(
        {"pk": 3, "carousel_media": [image(1), video, image(4)]},
        get_comments=False,
    )
    assert [bool(e.get("papilio_image")) for e in result["entries"]] == [
        True,
        False,
        True,
    ]
    assert len(result["entries"][1]["formats"]) == 1


def test_missing_video_is_never_replaced_by_cover_photo():
    with pytest.raises(ValueError, match="source_unavailable"):
        InstagramMediaIE()._extract_product_media(
            {**image(1), "media_type": 2}
        )


def test_missing_photo_fails_instead_of_silently_dropping_a_slide():
    with pytest.raises(ValueError, match="source_unavailable"):
        InstagramMediaIE()._extract_product_media({"pk": 1, "media_type": 1})


def test_dimensionless_graphql_uses_post_image_not_arbitrary_thumbnail():
    result = InstagramMediaIE()._extract_product_media(
        {
            "pk": 1,
            "media_type": 1,
            "display_uri": "https://cdninstagram.com/posted.jpg",
            "image_versions2": {
                "candidates": [
                    {"url": "https://cdninstagram.com/thumbnail.jpg"}
                ]
            },
        }
    )
    assert result["url"].endswith("posted.jpg")


@pytest.mark.parametrize("specific", [False, True])
def test_story_keeps_photos_and_videos_in_order(monkeypatch, specific):
    from yt_dlp import YoutubeDL

    from src.modules.sources.infra.instagram import InstagramStoryMediaIE

    photo = {**image(123), "id": "123", "taken_at": 1700000000}
    video = {
        "pk": 456,
        "id": "456",
        "media_type": 2,
        "video_versions": [
            {
                "url": "https://cdninstagram.com/story.mp4",
                "width": 480,
                "height": 480,
            }
        ],
        "image_versions2": image(456)["image_versions2"],
    }
    extractor = InstagramStoryMediaIE(YoutubeDL({"quiet": True}))
    monkeypatch.setattr(extractor, "_download_webpage", lambda *a, **k: "")
    monkeypatch.setattr(extractor, "_search_json", lambda *a, **k: {"pk": "7"})
    monkeypatch.setattr(
        extractor,
        "_download_json",
        lambda *a, **k: {
            "reels": {"7": {"items": [photo, video], "user": {"pk": "7"}}},
        },
    )
    monkeypatch.setattr(extractor, "_yes_playlist", lambda *a, **k: False)
    url = "https://www.instagram.com/stories/example/" + (
        "123/" if specific else ""
    )
    result = extractor._real_extract(url)
    entries = [result] if specific else result["entries"]
    assert [entry["id"] for entry in entries] == (
        ["B7"] if specific else ["B7", "HI"]
    )
    assert entries[0]["papilio_image"]
    if not specific:
        assert not entries[1].get("papilio_image")
        assert entries[1]["formats"][0]["url"].endswith("story.mp4")


def test_story_routes_to_image_aware_extractor(monkeypatch):
    from src.modules.sources.infra.instagram import (
        InstagramStoryMediaIE,
        instagram,
    )

    monkeypatch.setattr(
        InstagramStoryMediaIE, "extract", lambda self, url: {"story": True}
    )
    assert instagram(
        None, "https://www.instagram.com/stories/example/123/"
    ) == {"story": True}


def test_highlight_missing_video_fails_instead_of_silently_omitting_it(
    monkeypatch,
):
    from yt_dlp import YoutubeDL

    from src.modules.sources.infra.instagram import InstagramStoryMediaIE

    extractor = InstagramStoryMediaIE(YoutubeDL({"quiet": True}))
    monkeypatch.setattr(extractor, "_download_webpage", lambda *a, **k: "")
    monkeypatch.setattr(extractor, "_search_json", lambda *a, **k: {"pk": "7"})
    monkeypatch.setattr(
        extractor,
        "_download_json",
        lambda *a, **k: {
            "reels": {
                "highlight:123": {
                    "items": [image(1), {**image(2), "media_type": 2}],
                    "user": {"pk": "7", "is_private": False},
                }
            }
        },
    )
    with pytest.raises(ValueError, match="source_unavailable"):
        extractor._real_extract(
            "https://www.instagram.com/stories/highlights/123/"
        )


def test_highlight_uses_complete_native_api_without_login_wall_page(
    monkeypatch,
):
    from yt_dlp import YoutubeDL

    from src.modules.sources.infra.instagram import InstagramStoryMediaIE

    extractor = InstagramStoryMediaIE(YoutubeDL({"quiet": True}))

    def blocked_page(*args, **kwargs):
        raise AssertionError(
            "public highlight must not depend on login-wall HTML"
        )

    monkeypatch.setattr(extractor, "_download_webpage", blocked_page)
    calls = []

    def public_api(url, identity, **kwargs):
        calls.append((identity, kwargs.get("query")))
        return {
            "reels": {
                "highlight:123": {
                    "title": "Example highlight",
                    "items": [image(1), image(2)],
                    "user": {
                        "pk": "7",
                        "username": "example",
                        "is_private": False,
                    },
                }
            }
        }

    monkeypatch.setattr(extractor, "_download_json", public_api)
    result = extractor._real_extract(
        "https://www.instagram.com/stories/highlights/123/"
    )
    assert len(result["entries"]) == 2
    assert all(item["papilio_image"] for item in result["entries"])
    assert result["title"] == "Example highlight"
    assert calls == [("123", {"reel_ids": "highlight:123"})]


@pytest.mark.parametrize(
    "reel",
    [
        {"user": {"is_private": True}, "items": [image(1)]},
        {"user": {"is_private": False}, "items": []},
        {"user": {"is_private": False}, "items": [image(1), image(1)]},
        {"user": {"is_private": False}, "items": [{**image(1), "pk": None}]},
    ],
)
def test_highlight_rejects_private_empty_or_duplicate_members(
    monkeypatch, reel
):
    from yt_dlp import YoutubeDL

    from src.modules.sources.infra.instagram import InstagramStoryMediaIE

    extractor = InstagramStoryMediaIE(YoutubeDL({"quiet": True}))
    monkeypatch.setattr(
        extractor,
        "_download_json",
        lambda *a, **k: {"reels": {"highlight:123": reel}},
    )
    with pytest.raises(ValueError):
        extractor._real_extract(
            "https://www.instagram.com/stories/highlights/123/"
        )
