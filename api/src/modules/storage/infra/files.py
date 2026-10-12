import shutil
from uuid import UUID

from src.config.settings import Runtime


class LocalArtifacts:
    def __init__(self, config: Runtime):
        self.root = config.artifact_root

    def remove(self, id: str, token: str) -> None:
        stem = f"{UUID(id)}-{UUID(token)}"
        for suffix in ("part", "dat", "sha256"):
            (self.root / f"{stem}.{suffix}").unlink(missing_ok=True)
        directory = self.root / f"{stem}.items"
        if directory.is_symlink():
            directory.unlink()
        else:
            shutil.rmtree(directory, ignore_errors=True)
