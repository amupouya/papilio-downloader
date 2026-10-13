import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr, model_validator


class BotSettings(BaseModel):
    stars_enabled: bool = False
    token: SecretStr
    service_key: SecretStr = Field(min_length=32)
    backend_url: str = "http://api:8000"
    artifact_root: Path = Path("/artifacts")
    release: str = "development"
    telegram_api_url: str | None = None
    upload_seconds: int = Field(default=110, ge=30, le=1800)
    max_bytes: int = Field(default=50_000_000, ge=1024, le=2_000_000_000)

    @model_validator(mode="after")
    def validate_transport(self):
        if self.max_bytes > 50_000_000 and self.telegram_api_url is None:
            raise ValueError("Large uploads require a local Telegram Bot API")
        if self.telegram_api_url is not None:
            from urllib.parse import urlsplit

            url = urlsplit(self.telegram_api_url)
            if url.scheme not in {"http", "https"} or not url.hostname:
                raise ValueError("Invalid Telegram API URL")
            if url.username or url.password or url.query or url.fragment:
                raise ValueError(
                    "Telegram API URL must not contain credentials"
                )
        return self

    @classmethod
    def environment(cls):
        load_dotenv(os.getenv("PD_ENV_FILE", ".env"))
        return cls(
            stars_enabled=os.getenv("PD_STARS_ENABLED", "false").lower()
            == "true",
            token=SecretStr(os.environ["PD_BOT_TOKEN"]),
            service_key=SecretStr(os.environ["PD_SERVICE_KEY"]),
            backend_url=os.getenv("PD_BACKEND_URL", "http://api:8000"),
            artifact_root=Path(os.getenv("PD_ARTIFACT_ROOT", "/artifacts")),
            release=os.getenv("PD_RELEASE", "development"),
            telegram_api_url=os.getenv("PD_TELEGRAM_API_URL") or None,
            upload_seconds=int(os.getenv("PD_UPLOAD_SECONDS", "110")),
            max_bytes=int(os.getenv("PD_MAX_BYTES", "50000000")),
        )
