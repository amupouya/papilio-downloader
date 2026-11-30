"""Metadata for a prepared file with a context-owned temporary lifetime."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class StagedFile:
    path: Path
    storage_key: str
    sha256: str
    nonce: str
    size_bytes: int
    fingerprint: str
