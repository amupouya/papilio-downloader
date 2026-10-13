from pathlib import Path

import pytest

from src.modules.sources.domain.urls import safe_media_filename, safe_title


@pytest.mark.parametrize("suffix", [".mp4", ".mp3", ".jpg", ".webp", ".zip"])
@pytest.mark.parametrize(
    "title",
    [
        "Bitwise Operations tutorial #1?",
        "Artist / Album: Song? live #music",
        "آهنگ فارسی #تست / بخش؟",
        "A" * 400,
        "%2F../escape?",
        "",
    ],
)
def test_metadata_keeps_container_suffix_and_safe_basename(title, suffix):
    name = safe_media_filename(title, suffix)
    assert len(name) <= 120
    assert Path(name).name == name
    assert Path(name).suffix == suffix
    assert "/" not in name and "\\" not in name
    assert "#" not in name and "?" not in name


def test_title_is_text_instead_of_url_components():
    assert safe_title("one#two?three/four") == "one_two_three_four"


@pytest.mark.parametrize("suffix", ["../mp4", "", ".mp4?x", ".mp4/foo"])
def test_rejects_non_container_suffix(suffix):
    with pytest.raises(ValueError, match="incomplete_file"):
        safe_media_filename("title", suffix)
