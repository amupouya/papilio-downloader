from pathlib import Path

import yaml
from pydantic import BaseModel, Field, SecretStr, model_validator


class BotSettings(BaseModel):
    recognition_enabled: bool = False
    recognition_upload_bytes: int = Field(
        default=16_000_000, ge=1024, le=50_000_000
    )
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
    def from_config(cls):
        import os

        path = Path(os.getenv("PD_BOT_CONFIG", "bot.config.yml"))
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        bot = dict(data["bot"])
        if api_url := os.getenv("PD_TELEGRAM_API_URL"):
            bot["telegram_api_url"] = api_url
        if upload_seconds := os.getenv("PD_UPLOAD_SECONDS"):
            bot["upload_seconds"] = upload_seconds
        return cls.model_validate(bot)
