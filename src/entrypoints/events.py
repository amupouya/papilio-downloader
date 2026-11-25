"""Native Papilio Tasks download worker."""

from papilio.core.config import get_settings

from src.bootstrap.events import create_events_app
from src.settings.config import DownloaderSettings

app = create_events_app(get_settings(DownloaderSettings))
