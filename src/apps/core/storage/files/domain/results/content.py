from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PreparedContent:
    storage_key: str
    sha256: str
    nonce: str
    size_bytes: int
    fingerprint: str
