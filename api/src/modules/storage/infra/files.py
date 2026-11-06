import shutil
import time
from collections.abc import Callable
from uuid import UUID

from src.config.settings import Runtime
from src.modules.storage.domain.collections import ArtifactAttempt
from src.modules.storage.infra.activity import ArtifactActivity


class LocalArtifacts:
    def __init__(self, config: Runtime):
        self.root = config.artifact_root
        self.activity = ArtifactActivity(self.root)

    def hold(self, id: str, token: str):
        return self.activity.hold(id, token)

    def remove(self, id: str, token: str) -> None:
        with self.activity.deleting(id, token) as allowed:
            if allowed:
                self._remove(id, token)

    def _remove(self, id: str, token: str) -> None:
        stem = f"{UUID(id)}-{UUID(token)}"
        for suffix in ("part", "dat", "sha256"):
            (self.root / f"{stem}.{suffix}").unlink(missing_ok=True)
        directory = self.root / f"{stem}.items"
        if directory.is_symlink():
            directory.unlink()
        else:
            shutil.rmtree(directory, ignore_errors=True)

    def find_attempt(self, token: str) -> ArtifactAttempt | None:
        token = str(UUID(token))
        if not self.root.is_dir():
            return None
        for directory in self.root.glob(f"*-{token}.items"):
            if directory.is_symlink() or not directory.is_dir():
                raise ValueError("incomplete_file")
            try:
                job = str(UUID(directory.name[:36]))
            except ValueError:
                continue
            files = tuple(
                sorted(
                    directory.glob("*.dat"),
                    key=lambda path: (
                        int(path.stem) if path.stem.isdecimal() else -1
                    ),
                )
            )
            if not 1 <= len(files) <= 50 or any(
                file.is_symlink() or file.name != f"{i}.dat"
                for i, file in enumerate(files)
            ):
                raise ValueError("incomplete_file")
            return ArtifactAttempt(job, token, len(files))
        for path in self.root.glob(f"*-{token}.dat"):
            if path.is_symlink() or not path.is_file():
                raise ValueError("incomplete_file")
            try:
                job = str(UUID(path.name[:36]))
            except ValueError:
                continue
            if path.with_suffix(".items").exists():
                continue
            return ArtifactAttempt(job, token, 0)
        return None

    def stale(
        self, protected: tuple[str, ...], limit: int, age_seconds: int
    ) -> tuple[ArtifactAttempt, ...]:
        if not self.root.is_dir() or limit <= 0 or age_seconds < 0:
            return ()
        cutoff = time.time() - age_seconds
        protected_set = set(protected)
        found: dict[str, tuple[float, ArtifactAttempt]] = {}
        for path in self.root.iterdir():
            if path.suffix not in {".dat", ".items"}:
                continue
            if path.suffix == ".dat" and path.with_suffix(".items").exists():
                continue
            if path.is_symlink():
                continue
            stem = path.stem
            try:
                job = str(UUID(stem[:36]))
                token = str(UUID(stem[37:]))
            except ValueError:
                continue
            if stem != f"{job}-{token}" or stem in protected_set:
                continue
            try:
                with self.activity.deleting(job, token) as allowed:
                    if not allowed:
                        continue
                    attempt = self.find_attempt(token)
                    if attempt is None:
                        continue
                    modified = path.stat().st_mtime
                    if path.is_dir():
                        modified = max(
                            (
                                modified,
                                *(p.stat().st_mtime for p in path.iterdir()),
                            )
                        )
                    if modified >= cutoff:
                        continue
                    found[token] = (modified, attempt)
            except (FileNotFoundError, ValueError):
                continue
        ordered = sorted(found.values(), key=lambda item: item[0])[:limit]
        return tuple(attempt for _modified, attempt in ordered)

    def sweep(
        self,
        protected: tuple[str, ...],
        preserve_media: bool = False,
        can_remove: Callable[[str, str], bool] | None = None,
    ) -> int:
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
            if preserve_media and path.suffix in {".dat", ".items", ".sha256"}:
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
                with self.activity.deleting(job, attempt) as allowed:
                    if not allowed or path.lstat().st_mtime >= cutoff:
                        continue
                    if can_remove is not None and not can_remove(job, attempt):
                        continue
                    if path.is_symlink() or not path.is_dir():
                        path.unlink(missing_ok=True)
                    else:
                        shutil.rmtree(path)
                    removed += 1
            except FileNotFoundError:
                continue
        return removed
