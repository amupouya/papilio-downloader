from papilio.schemas.inputs import BaseDTO

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.settings.domain.dtos.types import (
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
