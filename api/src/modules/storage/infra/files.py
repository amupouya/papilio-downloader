from uuid import UUID

from src.config.settings import Runtime


class LocalArtifacts:
    def __init__(self, config: Runtime):
        self.root = config.artifact_root

    def remove(self, id: str, token: str) -> None:
        stem = f"{UUID(id)}-{UUID(token)}"
        for suffix in ("part", "dat", "sha256"):
            (self.root / f"{stem}.{suffix}").unlink(missing_ok=True)
