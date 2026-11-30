from dataclasses import dataclass, field

from pydantic import SecretStr


@dataclass(frozen=True, slots=True)
class BotAPICredentials:
    api_id: int
    api_hash: SecretStr = field(repr=False)
