from typing import Protocol


class IRadioJavanShareLinks(Protocol):
    async def resolve(self, code: str) -> str: ...
