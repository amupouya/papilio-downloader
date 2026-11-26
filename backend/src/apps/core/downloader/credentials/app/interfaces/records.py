from typing import Protocol

from src.shared.enums.channels import DownloadChannel


class ICredentialRecords(Protocol):
    async def replace(
        self, channel: DownloadChannel, ciphertext: str
    ) -> int: ...

    async def ciphertext(self, channel: DownloadChannel) -> str | None: ...

    async def has_credential(self, channel: DownloadChannel) -> bool: ...
