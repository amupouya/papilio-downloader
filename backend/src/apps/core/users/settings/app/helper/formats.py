"""Select the output format for the saved download mode."""

from src.apps.core.media.formats.domain.enums.format import OutputFormat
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
