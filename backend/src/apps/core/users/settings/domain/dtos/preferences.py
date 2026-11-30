from papilio.schemas.inputs import BaseDTO

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.settings.domain.dtos.formats import (
    AudioFormat,
    VideoFormat,
)
from src.apps.core.users.settings.domain.enums.mode import DownloadMode
from src.shared.enums.locales import TelegramLocale


class UserSettingsPatch(BaseDTO):
    language: TelegramLocale | None = None
    mode: DownloadMode = DownloadMode.ORIGINAL
    video_format: VideoFormat = OutputFormat.VIDEO_720
    audio_format: AudioFormat = OutputFormat.AUDIO

    @classmethod
    def from_output(cls, output: OutputFormat) -> "UserSettingsPatch":
        """Translate existing one-format settings into the matching choice."""
        match output:
            case (
                OutputFormat.VIDEO_360
                | OutputFormat.VIDEO_480
                | OutputFormat.VIDEO_720
                | OutputFormat.VIDEO_1080
            ):
                patch = cls(mode=DownloadMode.VIDEO, video_format=output)
            case (
                OutputFormat.AUDIO
                | OutputFormat.MP3_128
                | OutputFormat.MP3_192
                | OutputFormat.MP3_320
            ):
                patch = cls(mode=DownloadMode.AUDIO, audio_format=output)
            case _:
                patch = cls(mode=DownloadMode.ORIGINAL)
        return patch
