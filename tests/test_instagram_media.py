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
    result = InstagramMediaIE()._extract_product_media(
        {**image(1), "media_type": 2}
    )
    assert not result.get("papilio_image")
    assert not result["formats"]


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
