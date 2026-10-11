import os
from pathlib import Path
from typing import Any, Self

from dotenv import load_dotenv
from papilio.core.config import Settings, get_settings
from papilio_tasks.apps.taskiq import RedisSettings
from pydantic import BaseModel, Field, SecretStr, model_validator


class Runtime(BaseModel):
    service_key: SecretStr = Field(min_length=32)
    gateway_url: str = "http://bots:8080"
    artifact_root: Path = Path("/artifacts")
    max_bytes: int = Field(default=20_000_000, ge=1024, le=20_000_000)
    transfer_seconds: int = Field(default=180, ge=10, le=180)
    release: str = "development"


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
        ):
            if value := os.getenv(key):
                runtime[name] = value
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
