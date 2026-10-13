import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr


class BotSettings(BaseModel):
    stars_enabled: bool = False
    token: SecretStr
    service_key: SecretStr = Field(min_length=32)
    backend_url: str = "http://api:8000"
    artifact_root: Path = Path("/artifacts")
    release: str = "development"
    max_bytes: int = Field(default=50_000_000, ge=1024, le=50_000_000)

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
            max_bytes=int(os.getenv("PD_MAX_BYTES", "50000000")),
        )
