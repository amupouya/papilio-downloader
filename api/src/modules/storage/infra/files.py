import shutil
import time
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

    def sweep(self, protected: tuple[str, ...]) -> int:
        """Remove only owned, inactive attempts untouched for five minutes."""
        if not self.root.is_dir():
            return 0
        cutoff = time.time() - 300
        protected_set = set(protected)
        removed = 0
        for path in self.root.iterdir():
            if path.suffix not in {
                ".part",
                ".dat",
                ".sha256",
                ".items",
                ".work",
            }:
                continue
            stem = path.stem
            try:
                job = str(UUID(stem[:36]))
                attempt = str(UUID(stem[37:]))
            except ValueError:
                continue
            if stem != f"{job}-{attempt}" or stem in protected_set:
                continue
            try:
                if path.lstat().st_mtime >= cutoff:
                    continue
                if path.is_symlink() or not path.is_dir():
                    path.unlink(missing_ok=True)
                else:
                    shutil.rmtree(path)
                removed += 1
            except FileNotFoundError:
                continue
        return removed
