"""Read the network sidecar's short-lived local readiness assertion."""

import time
from pathlib import Path


class WarpReadiness:
    def __init__(self, path: Path):
        self.path = path

    def ready(self) -> bool:
        try:
            age = time.time() - self.path.stat().st_mtime
            return 0 <= age <= 15 and self.path.read_bytes() == b"ready\n"
        except OSError:
            return False
