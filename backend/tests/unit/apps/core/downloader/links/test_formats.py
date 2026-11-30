import pytest

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.formats import FormatChoices
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.shared.enums.channels import DownloadChannel

pytestmark = pytest.mark.unit


def test_selected_format_is_constrained_by_source_kind() -> None:
    track = LinkTarget(
        DownloadChannel.SOUNDCLOUD,
        LinkOperation.TRACK,
        "https://soundcloud.com/a/b",
    )
    photo = LinkTarget(
        DownloadChannel.TIKTOK,
        LinkOperation.PHOTO,
        "https://www.tiktok.com/@a/photo/1",
    )
    video = LinkTarget(
        DownloadChannel.YOUTUBE,
        LinkOperation.VIDEO,
        "https://youtu.be/abcdefghijk",
    )
    assert FormatChoices.for_target(track) == (
        OutputFormat.ORIGINAL,
        *OutputFormat.mp3(),
    )
    assert FormatChoices.for_target(photo) == (OutputFormat.ORIGINAL,)
    assert OutputFormat.AUDIO in FormatChoices.for_target(video)
    assert OutputFormat.VIDEO_720 in FormatChoices.for_target(video)
