from typing import Protocol

from src.apps.channels.radiojavan.shares.domain.models.targets import (
    ShareKind,
    ShareTarget,
)


class IRadioJavanShareLinks(Protocol):
    async def resolve(
        self, code: str, *, variant: ShareKind
    ) -> ShareTarget: ...
