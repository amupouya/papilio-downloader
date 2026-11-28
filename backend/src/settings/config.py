"""Downloader settings loaded by Papilio."""

from papilio.core.config import AppConfig, Settings
from pydantic import (
    AnyHttpUrl,
    BaseModel,
    Field,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
)

from src.settings.cli import CLIConfig


class NatsConfig(BaseModel):
    servers: list[str] = Field(min_length=1, repr=False)
    connect_timeout: PositiveFloat = 2.0


class SchedulerConfig(BaseModel):
    stream: str = "PAPILIO_DOWNLOADER_SCHEDULES"
    subject: str = "downloader.schedule"
    durable: str = "papilio-downloader"


class DownloadRoutingConfig(BaseModel):
    opaque_redirects: NonNegativeInt = 5
    source_redirects: NonNegativeInt = 5
    format_inspection_timeout: PositiveFloat = 20.0


class TelegramAPIConfig(BaseModel):
    local_url: AnyHttpUrl | None = None
    large_upload_timeout: PositiveInt = 900


class DownloaderSettings(Settings):
    """Use the native settings with the downloader's application roots."""

    app: AppConfig = AppConfig(
        modules=[
            "src.apps.core",
            "src.apps.telegram",
            "src.apps.telegram_ui",
            "src.apps.channels",
        ],
        settings="src.settings.config.DownloaderSettings",
        tables_path="infra.pg.tables",
    )
    cli: CLIConfig = Field(default_factory=CLIConfig)
    download_proxy_port: int | None = Field(default=None, ge=1, le=65535)
    tiktok_resolver_url: AnyHttpUrl | None = Field(default=None, repr=False)
    download_routing: DownloadRoutingConfig = Field(
        default_factory=DownloadRoutingConfig
    )
    telegram_api: TelegramAPIConfig = Field(default_factory=TelegramAPIConfig)
    nats: NatsConfig | None = None
    scheduler: SchedulerConfig = Field(default_factory=SchedulerConfig)
