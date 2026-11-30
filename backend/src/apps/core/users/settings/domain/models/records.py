from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import EnumField, ForeignKeyField

from src.apps.core.media.formats.domain.options import OutputFormat
from src.shared.enums.locales import TelegramLocale

from ..options import DownloadMode


class UserSettingsModel(PersistenceEntity):
    id: int = ForeignKeyField(
        "tbl_user_profiles.id", primary_key=True, ondelete="CASCADE"
    )
    language: TelegramLocale | None = EnumField(
        TelegramLocale, length=2, nullable=True, default=None
    )
    mode: DownloadMode = EnumField(
        DownloadMode,
        length=8,
        default=DownloadMode.ORIGINAL,
        server_default="original",
    )
    video_format: OutputFormat = EnumField(
        OutputFormat,
        length=16,
        default=OutputFormat.VIDEO_720,
        server_default="v720",
    )
    audio_format: OutputFormat = EnumField(
        OutputFormat,
        length=16,
        default=OutputFormat.AUDIO,
        server_default="audio",
    )

    @property
    def output_format(self) -> OutputFormat:
        """Resolve the selected mode to a supported download option."""
        if self.mode is DownloadMode.VIDEO:
            choice = self.video_format
        elif self.mode is DownloadMode.AUDIO:
            choice = self.audio_format
        else:
            choice = OutputFormat.ORIGINAL
        return choice
