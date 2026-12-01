"""Resolve saved formats and map explicit format choices."""

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.settings.domain.dtos.preferences import (
    UserSettingsPatch,
)
from src.apps.core.users.settings.domain.enums.mode import DownloadMode
from src.apps.core.users.settings.domain.models.db import UserSettingsModel


class SettingsFormat:
    @staticmethod
    def resolve(settings: UserSettingsModel) -> OutputFormat:
        """Return the format selected by the user's current download mode."""
        choice = OutputFormat.ORIGINAL
        if settings.mode is DownloadMode.VIDEO:
            choice = settings.video_format
        elif settings.mode is DownloadMode.AUDIO:
            choice = settings.audio_format
        return choice

    @staticmethod
    def from_output(output: OutputFormat) -> UserSettingsPatch:
        """Translate existing one-format settings into the matching choice."""
        match output:
            case (
                OutputFormat.VIDEO_360
                | OutputFormat.VIDEO_480
                | OutputFormat.VIDEO_720
                | OutputFormat.VIDEO_1080
            ):
                patch = UserSettingsPatch(
                    mode=DownloadMode.VIDEO, video_format=output
                )
            case (
                OutputFormat.AUDIO
                | OutputFormat.MP3_128
                | OutputFormat.MP3_192
                | OutputFormat.MP3_320
            ):
                patch = UserSettingsPatch(
                    mode=DownloadMode.AUDIO, audio_format=output
                )
            case _:
                patch = UserSettingsPatch(mode=DownloadMode.ORIGINAL)
        return patch
