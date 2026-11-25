from typing import Protocol

from src.apps.channels.radiojavan.shares.domain.targets import ShareKind


class IRadioJavanShareLinks(Protocol):
    async def resolve(self, code: str, *, variant: ShareKind) -> str: ...
