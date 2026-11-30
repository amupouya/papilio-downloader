from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import EnumField, ForeignKeyField

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.settings.domain.enums.mode import DownloadMode
from src.shared.enums.locales import TelegramLocale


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
