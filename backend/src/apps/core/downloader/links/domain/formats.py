from pathlib import PurePosixPath
from urllib.parse import urlsplit

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.shared.enums.channels import DownloadChannel


class FormatChoices:
    _audio = frozenset(
        {Op.TRACK, Op.SET, Op.ALBUM, Op.SONG, Op.PODCAST, Op.SPACE}
    )
    _audio_channels = frozenset(
        {DownloadChannel.SPOTIFY, DownloadChannel.SOUNDCLOUD}
    )
    _audio_suffixes = frozenset(
        {".mp3", ".m4a", ".ogg", ".opus", ".wav", ".flac", ".aac"}
    )
    _video_suffixes = frozenset({".mp4", ".mov", ".mkv", ".webm", ".ts"})
    _original = (OutputFormat.ORIGINAL,)

    @classmethod
    def for_target(cls, target: LinkTarget) -> tuple[OutputFormat, ...]:
        """Offer format choices from the local classification of a link."""
        suffix = PurePosixPath(urlsplit(target.url).path).suffix.lower()
        if (
            target.channel in cls._audio_channels
            or target.operation in cls._audio
            or (
                target.channel is DownloadChannel.RADIOJAVAN
                and target.operation is Op.PLAYLIST
            )
            or (target.operation is Op.PROBE and suffix in cls._audio_suffixes)
        ):
            result = (*cls._original, *OutputFormat.mp3())
        elif target.operation in {Op.PHOTO, Op.SEARCH} or (
            target.operation is Op.PROBE
            and suffix
            and suffix not in cls._video_suffixes
            and suffix not in {".html", ".htm"}
        ):
            result = cls._original
        else:
            result = (
                *cls._original,
                *OutputFormat.video(),
                OutputFormat.AUDIO,
                *OutputFormat.mp3(),
            )
        return result

    @classmethod
    def default(cls, target: LinkTarget, saved: OutputFormat) -> OutputFormat:
        """Apply the saved choice wherever the target category supports it."""
        return (
            saved if saved in cls.for_target(target) else OutputFormat.ORIGINAL
        )
