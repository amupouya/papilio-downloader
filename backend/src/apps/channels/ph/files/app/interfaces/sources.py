from contextlib import AbstractAsyncContextManager
from typing import Protocol

from src.apps.channels.ph.files.domain.results.sources import FileSource


class IFileSource(Protocol):
    def open(
        self, url: str, *, max_bytes: int
    ) -> AbstractAsyncContextManager[FileSource]:
        """Inspect a public response and borrow its body for the context."""
        ...
