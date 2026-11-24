"""HTTP process entrypoint."""

from fastapi import FastAPI
from papilio.core.config import get_settings

from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings

settings = get_settings(DownloaderSettings)
app: FastAPI = create_api_app(settings)
