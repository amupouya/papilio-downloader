"""Stored Telegram photo identities."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TelegramImageReference:
    bot_id: int
    file_id: int
