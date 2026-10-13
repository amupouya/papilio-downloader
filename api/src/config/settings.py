import os
from pathlib import Path
from typing import Any, Literal, Self

from dotenv import load_dotenv
from papilio.core.config import Settings, get_settings
from papilio_tasks.apps.taskiq import RedisSettings
from pydantic import BaseModel, Field, SecretStr, model_validator


class Runtime(BaseModel):
    service_key: SecretStr = Field(min_length=32)
    gateway_url: str = "http://bots:8080"
    artifact_root: Path = Path("/artifacts")
    max_bytes: int = Field(default=50_000_000, ge=1024, le=2_000_000_000)
    source_js_jitless: bool = True
    source_js_concurrency: int = Field(default=1, ge=1, le=4)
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
    source_engine_socket: Path | None = None
    source_engine_key: SecretStr | None = Field(default=None, min_length=32)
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


class DownloaderSettings(Settings):
    downloader: Runtime
    tasks: RedisSettings

    @model_validator(mode="before")
    @classmethod
    def environment(cls, raw: Any) -> Any:
        data = dict(raw)
        database = dict(data.get("db", {}))
        if dsn := os.getenv("PD_DATABASE_URL"):
            database["dsn"] = dsn
        data["db"] = database
        tasks = dict(data.get("tasks", {}))
        if url := os.getenv("PD_REDIS_URL"):
            tasks["url"] = url
        data["tasks"] = tasks
        runtime = dict(data.get("downloader", {}))
        for name, key in (
            ("service_key", "PD_SERVICE_KEY"),
            ("gateway_url", "PD_GATEWAY_URL"),
            ("artifact_root", "PD_ARTIFACT_ROOT"),
            ("release", "PD_RELEASE"),
            ("max_bytes", "PD_MAX_BYTES"),
            ("transfer_seconds", "PD_TRANSFER_SECONDS"),
            ("delivery_seconds", "PD_DELIVERY_SECONDS"),
            ("source_js_jitless", "PD_SOURCE_JS_JITLESS"),
            ("source_js_concurrency", "PD_SOURCE_JS_CONCURRENCY"),
            ("source_engine_socket", "PD_SOURCE_ENGINE_SOCKET"),
            ("spotify_primary_source", "PD_SPOTIFY_PRIMARY_SOURCE"),
            ("spotify_youtube_fallback", "PD_SPOTIFY_YOUTUBE_FALLBACK"),
            ("source_engine_key", "PD_SOURCE_ENGINE_KEY"),
            ("source_session_key", "PD_SOURCE_SESSION_KEY"),
            ("source_session_key_id", "PD_SOURCE_SESSION_KEY_ID"),
            ("youtube_account", "PD_YOUTUBE_ACCOUNT"),
            (
                "source_session_check_seconds",
                "PD_SOURCE_SESSION_CHECK_SECONDS",
            ),
            (
                "source_session_retry_seconds",
                "PD_SOURCE_SESSION_RETRY_SECONDS",
            ),
        ):
            if value := os.getenv(key):
                runtime[name] = value
        if sources := os.getenv("PD_SOURCE_ENGINE_SOURCES"):
            runtime["source_engine_sources"] = sources.split(",")
        data["downloader"] = runtime
        return data

    @model_validator(mode="after")
    def valid_database(self) -> Self:
        if self.db is None or not self.db.dsn.startswith("mysql+aiomysql://"):
            raise ValueError("Configure MySQL with aiomysql")
        return self


def load_settings() -> DownloaderSettings:
    load_dotenv(os.getenv("PD_ENV_FILE", ".env"))
    os.environ.setdefault("PAPILIO_CONFIG", "config.yml.sample")
    return get_settings(DownloaderSettings)
