import hashlib
from pathlib import Path

from downloader_bot.config.settings import BotSettings
from downloader_contracts.api import DeliveryRequest


class SharedArtifactReader:
    def __init__(self, settings: BotSettings):
        self.root = settings.artifact_root
        self.max_bytes = settings.max_bytes

    def verified_path(self, request: DeliveryRequest) -> Path | None:
        stem = f"{request.id}-{request.token}"
        directory = self.root / f"{stem}.items"
        if request.item_index is not None and directory.is_symlink():
            return None
        path = (
            directory / f"{request.item_index}.dat"
            if request.item_index is not None
            else self.root / f"{stem}.dat"
        )
        checksum = path.with_suffix(".sha256")
        if path.is_symlink() or checksum.is_symlink() or not path.is_file():
            return None
        if (
            path.stat().st_size != request.bytes
            or request.bytes > self.max_bytes
        ):
            return None
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if digest != checksum.read_text().strip():
            return None
        return path
