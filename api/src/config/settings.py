from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from papilio.core.config import Settings, get_settings
from papilio_tasks.apps.taskiq import RedisSettings
from pydantic import BaseModel, Field, SecretStr, model_validator

from downloader_contracts.reminders import ReminderPolicy


@dataclass(frozen=True, kw_only=True)
class TaskSettings(RedisSettings):
    broker_url: SecretStr
    separate_queues: bool = False
    consumer_lanes: tuple[str, ...] = ()


class Runtime(BaseModel):
    required_download_channel: Literal["@porteghal_net"] | None = None
    search_engine_url: str | None = None
    search_cache_root: Path = Path("/tmp/papilio-search-cache")
    search_seconds: int = Field(default=12, ge=5, le=20)
    telegram_file_cache_enabled: bool = False
    telegram_bot_id: int | None = Field(default=None, gt=0)
    pipeline_enabled: bool = False
    public_coalescing_enabled: bool = False
    fair_playlists_enabled: bool = False
    queue_capacity: int = Field(default=20, ge=2, le=10000)
    owner_queue_capacity: int = Field(default=2, ge=1, le=20)
    tiktok_resolver_url: str | None = None
    tiktok_resolver_interval_seconds: float = Field(default=1.1, ge=1, le=60)
    reminders: ReminderPolicy = Field(default_factory=ReminderPolicy)
    recognition_upload_bytes: int = Field(
        default=16_000_000, ge=1024, le=50_000_000
    )
    recognition_sample_seconds: int = Field(default=12, ge=4, le=12)
    recognition_process_seconds: int = Field(default=30, ge=10, le=30)
    service_key: SecretStr = Field(min_length=32)
    gateway_url: str = "http://bots:8080"
    artifact_root: Path = Path("/artifacts")
    max_bytes: int = Field(default=50_000_000, ge=1024, le=2_000_000_000)
    source_js_jitless: bool = True
    artifact_cache_seconds: int = Field(default=86400, ge=0, le=2592000)
    source_js_concurrency: int = Field(default=1, ge=1, le=4)
    source_fragment_concurrency: int = Field(default=2, ge=1, le=4)
    transfer_seconds: int = Field(default=180, ge=10, le=1800)
    release: str = "development"
    delivery_seconds: int = Field(default=130, ge=30, le=1800)
    source_session_key: SecretStr | None = None
    source_session_key_id: str = Field(
        default="primary", min_length=1, max_length=64
    )
    source_engine_sources: list[Literal["youtube", "spotify"]] = Field(
        default_factory=lambda: ["youtube"]
    )
    spotify_primary_source: Literal["soundcloud", "youtube"] = "soundcloud"
    spotify_youtube_fallback: bool = False
    spotify_transfer_attempts: int = Field(default=3, ge=1, le=5)
    spotify_retry_seconds: float = Field(default=1, ge=0, le=30)
    instagram_transfer_attempts: int = Field(default=3, ge=1, le=5)
    instagram_retry_seconds: float = Field(default=1, ge=0, le=30)
    source_engine_socket: Path | None = None
    source_engine_key: SecretStr | None = Field(default=None, min_length=32)
    unknown_engine_socket: Path | None = None
    unknown_engine_key: SecretStr | None = Field(default=None, min_length=32)
    youtube_account: str | None = Field(default=None, max_length=80)
    source_session_check_seconds: int = Field(default=3600, ge=60, le=86400)
    source_session_retry_seconds: int = Field(default=900, ge=60, le=14400)
    source_session_probe_seconds: int = Field(default=20, ge=5, le=60)
    source_session_refresh_grace_seconds: int = Field(
        default=300, ge=0, le=3600
    )
    source_session_probe_url: str = "https://www.youtube.com/"
    source_session_max_cookie_bytes: int = Field(
        default=1_000_000, ge=1024, le=1_000_000
    )

    @model_validator(mode="after")
    def authenticated_source_requires_key(self) -> Self:
        if (self.unknown_engine_socket is None) != (
            self.unknown_engine_key is None
        ):
            raise ValueError("Unknown-source engine requires socket and key")
        if self.telegram_file_cache_enabled and self.telegram_bot_id is None:
            raise ValueError(
                "Telegram reference cache requires a bot identity"
            )
        if self.youtube_account and self.source_session_key is None:
            raise ValueError(
                "Configured YouTube account requires source_session_key"
            )
        return self


class ObjectStorage(BaseModel):
    enabled: bool = False
    provider: Literal["arvan"] = "arvan"
    endpoint: str = ""
    region: str = ""
    bucket: str = ""
    access_key: SecretStr | None = None
    secret_key: SecretStr | None = None

    @model_validator(mode="after")
    def complete_when_enabled(self) -> Self:
        if not self.enabled:
            return self
        if (
            not self.endpoint
            or not self.region
            or not self.bucket
            or self.access_key is None
            or self.secret_key is None
        ):
            raise ValueError(
                "Object storage requires endpoint, region, bucket and keys"
            )
        endpoint = urlsplit(self.endpoint)
        if (
            endpoint.scheme != "https"
            or not endpoint.hostname
            or endpoint.username is not None
            or endpoint.password is not None
            or endpoint.path not in {"", "/"}
        ):
            raise ValueError(
                "Object storage endpoint must be a bare HTTPS origin"
            )
        if (
            not self.access_key.get_secret_value().strip()
            or not self.secret_key.get_secret_value().strip()
        ):
            raise ValueError("Object storage keys cannot be empty")
        return self


class SourceEngineSettings(BaseModel):
    service_key: SecretStr | None = None
    artifact_root: Path = Path("/source-engine-artifacts")
    max_bytes: int = Field(default=50_000_000, ge=1024, le=2_000_000_000)
    source_fragment_concurrency: int = Field(default=2, ge=1, le=4)
    release: str = "development"
    port: int = Field(default=8091, ge=1, le=65535)


class DownloaderSettings(Settings):
    downloader: Runtime
    tasks: TaskSettings
    object_storage: ObjectStorage = Field(default_factory=ObjectStorage)
    source_engine: SourceEngineSettings = Field(
        default_factory=SourceEngineSettings
    )

    @model_validator(mode="after")
    def valid_database(self) -> Self:
        if self.db is None or not self.db.dsn.startswith("mysql+aiomysql://"):
            raise ValueError("Configure MySQL with aiomysql")
        return self


def load_settings() -> DownloaderSettings:
    import os

    os.environ.setdefault(
        "PAPILIO_CONFIG",
        "config.yml" if Path("config.yml").exists() else "config.yml.sample",
    )
    return get_settings(DownloaderSettings)
