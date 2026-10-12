from collections.abc import Awaitable, Callable
from typing import Protocol

from downloader_contracts.api import TransferProgress

Progress = Callable[[TransferProgress], Awaitable[bool]]


class ISourceTransfers(Protocol):
    def validate(self, url: str) -> str: ...

    async def download(
        self, id: str, token: str, url: str, progress: Progress
    ) -> tuple[int, str]: ...


class DirectFileEngine(Protocol):
    async def download(
        self, id: str, token: str, url: str, progress: Progress
    ) -> tuple[int, str]: ...


class ExtractorEngine(Protocol):
    async def download(
        self, id: str, token: str, url: str, progress: Progress
    ) -> tuple[int, str]: ...
