"""Configuration for the standalone, credential-isolated unknown engine."""

from pathlib import Path

from papilio.core.config import Settings
from pydantic import BaseModel, Field, SecretStr


class UnknownEngineSettings(BaseModel):
    service_key: SecretStr = Field(min_length=32)
    socket: Path = Path("/run/unknown-engine/engine.sock")
    readiness: Path = Path("/run/warp-readiness/ready")
    artifact_root: Path = Path("/unknown-artifacts")
    max_bytes: int = Field(default=50_000_000, ge=1024, le=2_000_000_000)
    transfer_seconds: int = Field(default=180, ge=10, le=1800)
    source_fragment_concurrency: int = Field(default=2, ge=1, le=4)
    release: str = "development"


class UnknownSettings(Settings):
    unknown_engine: UnknownEngineSettings
